const fs = require('fs');
const path = require('path');
const vm = require('vm');
const closer = require('../server/lib/closer');

const CLOSE = '2026-11-30T10:00:00Z';
const CLOSE_ISO = '2026-11-30T10:00:00.000Z';

function payload(overrides) {
  const base = {
    event: 'onDealUpdate',
    timestamp: 1796032800,
    iparams: { close_on: 'Won or Lost', add_note: true },
    data: {
      deal: { id: 42, stage_updated_time: { value: CLOSE }, updated_at: { value: '2026-11-30T10:00:05Z' } },
      associations: { deal_stage: { id: 9, forecast_type: 'Won', name: 'Won' } },
      changes: { model_changes: { deal_stage_id: [8, 9] } }
    }
  };
  return Object.assign(base, overrides || {});
}

function dealBody() {
  return {
    deal: { id: 42, deal_stage_id: 9, stage_updated_time: CLOSE, closed_date: '2026-11-30' },
    deal_stages: [{ id: 9, forecast_type: 'Closed Won' }],
    tasks: [
      { id: 1, status: 0, title: 'Send contract' },
      { id: 2, status: 1, title: 'Already done' }
    ],
    appointments: [
      { id: 10, status: 0, from_date: '2026-12-02T09:00:00Z', end_date: '2026-12-02T09:30:00Z' },
      { id: 11, status: 0, from_date: '2026-11-20T09:00:00Z', end_date: '2026-11-20T10:00:00Z' },
      { id: 12, status: 1 }
    ],
    sales_activities: [
      { id: 20, status: false, title: 'Demo call' },
      { id: 21, status: true, title: 'Logged call' },
      { id: 22, title: 'No status field' }
    ]
  };
}

/** Everything completed, as the verification read would see it after a clean run. */
function completedBody() {
  const body = dealBody();
  ['tasks', 'appointments'].forEach(k => body[k].forEach(r => { r.status = 1; }));
  body.sales_activities.forEach(r => { r.status = true; });
  return body;
}

function fakeApi(bodies, failures) {
  const calls = [];
  let reads = 0;
  const list = Array.isArray(bodies) ? bodies : [bodies, completedBody()];
  const api = async (name, opts) => {
    calls.push({ name, opts });
    const fail = failures && failures(name, opts);
    if (fail) throw fail;
    if (name !== 'getDeal') return {};
    const body = list[Math.min(reads++, list.length - 1)];
    if (body instanceof Error) throw body;
    return body;
  };
  return { api, calls };
}

const byName = (calls, n) => calls.filter(c => c.name === n);

describe('handleDealUpdate', () => {
  it('marks every open task, meeting and sales activity completed at the close time', async () => {
    const { api, calls } = fakeApi(dealBody());
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.outcome).toBe('won');
    expect(out.closeTime).toBe(CLOSE_ISO);

    expect(byName(calls, 'updateTask').map(c => c.opts.context.id)).toEqual([1]);
    expect(byName(calls, 'updateTask')[0].opts.body).toEqual({ task: { status: 1, completed_date: CLOSE_ISO } });

    expect(byName(calls, 'updateAppointment').map(c => c.opts.context.id)).toEqual([10, 11]);
    expect(byName(calls, 'updateAppointment')[0].opts.body).toEqual({ appointment: { status: 1, completed_date: CLOSE_ISO } });

    expect(byName(calls, 'updateSalesActivity').map(c => c.opts.context.id)).toEqual([20, 22]);
    expect(byName(calls, 'updateSalesActivity')[0].opts.body).toEqual({ sales_activity: { status: true, completed_date: CLOSE_ISO } });

    expect(byName(calls, 'getDeal')).toHaveLength(2);
    const note = byName(calls, 'addNote')[0].opts.body.note;
    expect(note.targetable_type).toBe('Deal');
    expect(note.targetable_id).toBe(42);
    expect(note.description).toContain('Won on 2026-11-30 10:00 UTC');
    expect(note.description).toContain('Marked completed: 1 task, 2 meetings, 2 sales activities.');
    expect(note.description).not.toContain('Could not');
  });

  it('reports records Freshsales accepted but left open', async () => {
    const after = completedBody();
    after.sales_activities[0].status = false;
    after.appointments[0].status = 0;
    const { api, calls } = fakeApi([dealBody(), after]);
    const out = await closer.handleDealUpdate(payload(), api);
    const failed = out.results.filter(r => !r.ok);
    expect(failed.map(r => r.kind + r.id)).toEqual(['appointment10', 'sales_activity20']);
    const note = byName(calls, 'addNote')[0].opts.body.note.description;
    expect(note).toContain('Marked completed: 1 task, 1 meeting, 1 sales activity.');
    expect(note).toContain('Could not complete 2 items');
    expect(note).toContain('sales_activity 20 (Freshsales ignored the completed flag; check that this sales activity type has "Mark as completed" enabled)');
    expect(note).toContain('appointment 10 (Freshsales ignored the completed flag)');
  });

  it('keeps the update results when the verification read fails', async () => {
    const { api } = fakeApi([dealBody(), new Error('timeout')]);
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results.every(r => r.ok)).toBe(true);
  });

  it('ignores updates that do not touch the stage, pipeline or close date', async () => {
    const { api, calls } = fakeApi(dealBody());
    const p = payload();
    p.data.changes.model_changes = { amount: [1, 2] };
    expect(await closer.handleDealUpdate(p, api)).toEqual({ skipped: 'no stage change', dealId: 42, changed: ['amount'] });
    expect(calls).toHaveLength(0);
  });

  it('runs on any close-related change and on events without change details', async () => {
    const shapes = [{ closed_date: [null, '2026-11-30'] }, { deal_stage: [8, 9] }, { won_reason: [null, 'x'] }, { deal_pipeline_id: [1, 2] }, undefined];
    for (const changes of shapes) {
      const { api, calls } = fakeApi(dealBody());
      const p = payload();
      if (changes) p.data.changes.model_changes = changes; else delete p.data.changes;
      expect((await closer.handleDealUpdate(p, api)).outcome).toBe('won');
      expect(byName(calls, 'updateTask')).toHaveLength(1);
    }
  });

  it('trusts the deal over a stale stage in the event payload', async () => {
    // The UI's Won popup can send the previous (open) stage; the deal read shows it is Won.
    const { api, calls } = fakeApi(dealBody());
    const p = payload();
    p.data.associations.deal_stage.forecast_type = 'Open';
    expect((await closer.handleDealUpdate(p, api)).outcome).toBe('won');
    expect(byName(calls, 'updateTask')).toHaveLength(1);
  });

  it('does nothing when the deal is in an open stage', async () => {
    const body = dealBody();
    body.deal_stages[0].forecast_type = 'Open';
    const { api, calls } = fakeApi(body);
    const p = payload();
    p.data.associations.deal_stage.forecast_type = 'Open';
    expect(await closer.handleDealUpdate(p, api)).toEqual({ skipped: 'stage is not a selected closed outcome', stage: 'open', dealId: 42, changed: ['deal_stage_id'] });
    expect(calls.map(c => c.name)).toEqual(['getDeal']);
  });

  it('respects the Won-only setting', async () => {
    const body = dealBody();
    body.deal_stages[0].forecast_type = 'Closed Lost';
    const { api, calls } = fakeApi(body);
    const out = await closer.handleDealUpdate(payload({ iparams: { close_on: 'Won' } }), api);
    expect(out.skipped).toBeTruthy();
    expect(out.stage).toBe('lost');
    expect(calls.map(c => c.name)).toEqual(['getDeal']);
  });

  it('reads the stage from the deal when the payload has none', async () => {
    const body = dealBody();
    body.deal_stages[0].forecast_type = 'Closed Lost';
    const { api } = fakeApi(body);
    const p = payload({ iparams: { close_on: 'Lost', add_note: 'false' } });
    delete p.data.associations;
    const out = await closer.handleDealUpdate(p, api);
    expect(out.outcome).toBe('lost');
    expect(out.note).toBeUndefined();
  });

  it('falls back to the payload stage when the deal read has no stage list', async () => {
    const body = dealBody();
    delete body.deal_stages;
    const out = await closer.handleDealUpdate(payload(), fakeApi(body).api);
    expect(out.outcome).toBe('won');
  });

  it('retries without the completed date when the field is rejected', async () => {
    const { api, calls } = fakeApi(dealBody(), (name, opts) =>
      name === 'updateSalesActivity' && opts.body.sales_activity.completed_date ? { status: 400 } : null);
    const out = await closer.handleDealUpdate(payload(), api);
    const sa = byName(calls, 'updateSalesActivity');
    expect(sa).toHaveLength(4);
    expect(sa.map(c => c.opts.body)).toContainEqual({ sales_activity: { status: true } });
    expect(out.results.find(r => r.kind === 'sales_activity').note).toBe('completed without a completed date');
  });

  it('reports a failed retry', async () => {
    const { api } = fakeApi(dealBody(), (name, opts) =>
      name === 'updateTask' ? { status: opts.body.task.completed_date ? 400 : 422 } : null);
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results.find(r => r.kind === 'task')).toMatchObject({ ok: false, note: 'HTTP 422' });
  });

  it('keeps going when updates fail and lists them in the note', async () => {
    const { api, calls } = fakeApi(dealBody(), (name) => {
      if (name === 'updateTask') return { status: 403 };
      if (name === 'updateSalesActivity') return { status: 500 };
      if (name === 'updateAppointment') return new Error('timeout');
      if (name === 'addNote') return { status: 429 };
      return null;
    });
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results.filter(r => !r.ok)).toHaveLength(5);
    expect(byName(calls, 'getDeal')).toHaveLength(1);
    const note = byName(calls, 'addNote')[0].opts.body.note.description;
    expect(note).toContain('Could not complete 5 items');
    expect(note).toContain('task 1 (HTTP 403)');
    expect(note).toContain('appointment 10 (timeout)');
    expect(out.note).toEqual({ kind: 'note', id: 42, ok: false, note: 'HTTP 429' });
  });

  it('adds no note when there was nothing to close', async () => {
    const { api, calls } = fakeApi({ deal: { id: 42 }, tasks: [{ id: 2, status: 1 }] });
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results).toHaveLength(0);
    expect(calls.map(c => c.name)).toEqual(['getDeal']);
  });

  it('writes singular and plural counts in the note', () => {
    const results = [
      { kind: 'task', ok: true }, { kind: 'task', ok: true },
      { kind: 'appointment', ok: true }, { kind: 'appointment', ok: true },
      { kind: 'sales_activity', ok: true }, { kind: 'sales_activity', ok: true }
    ];
    expect(closer.summaryNote('lost', new Date(CLOSE), results)).toContain('Lost on 2026-11-30 10:00 UTC.\nMarked completed: 2 tasks, 2 meetings, 2 sales activities.');
    expect(closer.summaryNote('won', new Date(CLOSE), [{ kind: 'task', ok: false, id: 1, note: 'x' }])).toContain('Could not complete 1 item: task 1 (x).');
  });
});

describe('close time', () => {
  const at = (deal, p) => closer.closeTimeOf(deal, p || payload()).toISOString();

  it('uses the time the deal was marked Won when no other date was picked', () => {
    expect(at({ stage_updated_time: '2026-12-02T08:47:42+00:00', closed_date: '2026-12-02' })).toBe('2026-12-02T08:47:42.000Z');
    // Won at 23:08 UTC: the account's local date may already be the next day.
    expect(at({ stage_updated_time: '2026-12-01T23:08:13Z', closed_date: '2026-12-02' })).toBe('2026-12-01T23:08:13.000Z');
    expect(at({ stage_updated_time: '2026-12-02T01:00:00Z', closed_date: '2026-12-01' })).toBe('2026-12-02T01:00:00.000Z');
    expect(at({ stage_updated_time: '2026-12-02T08:47:42Z', closed_date: null })).toBe('2026-12-02T08:47:42.000Z');
    expect(at({ stage_updated_time: '2026-12-02T08:47:42Z', closed_date: 'soon' })).toBe('2026-12-02T08:47:42.000Z');
  });

  it('uses a closed date picked in the popup, at the Won time of day', () => {
    expect(at({ stage_updated_time: '2026-12-02T08:47:42Z', closed_date: '2026-11-25' })).toBe('2026-11-25T08:47:42.000Z');
    expect(at({ stage_updated_time: '2026-12-02T08:47:42Z', closed_date: { value: '2026-12-10' } })).toBe('2026-12-10T08:47:42.000Z');
    expect(at({ stage_updated_time: '2026-12-02T08:47:42Z', closed_date: '2026-13-45' })).toBe('2026-12-02T08:47:42.000Z');
  });

  it('falls back to the event payload and then the event time', () => {
    expect(at({})).toBe(CLOSE_ISO);
    expect(at(undefined)).toBe(CLOSE_ISO);
    const p = payload();
    p.data.deal.stage_updated_time = { value: null };
    expect(at({}, p)).toBe('2026-11-30T10:00:05.000Z');
    const q = payload();
    q.data.deal = { id: 1 };
    expect(closer.closeTimeOf({}, q).getTime()).toBe(1796032800 * 1000);
    expect(closer.closeTimeOf({ stage_updated_time: 'not a date' }, { data: {} })).toBeInstanceOf(Date);
  });
});

describe('helpers', () => {
  it('maps forecast types to outcomes', () => {
    expect(closer.outcomeOf('Closed Won')).toBe('won');
    expect(closer.outcomeOf('Lost')).toBe('lost');
    expect(closer.outcomeOf('Open')).toBeNull();
    expect(closer.outcomeOf(undefined)).toBeNull();
    expect(closer.outcomeFromDealResponse({})).toBeNull();
  });

  it('filters by the chosen outcome', () => {
    expect(closer.wantsOutcome(undefined, 'lost')).toBe(true);
    expect(closer.wantsOutcome('Lost', 'won')).toBe(false);
    expect(closer.wantsOutcome('Won', 'won')).toBe(true);
    expect(closer.wantsOutcome('Won', null)).toBe(false);
  });

  it('decides which records are completed', () => {
    const done = Object.fromEntries(closer.KINDS.map(k => [k.kind, k.isDone]));
    expect(done.task({ status: '1' })).toBe(true);
    expect(done.task({ status: 0 })).toBe(false);
    expect(done.appointment({})).toBe(false);
    expect(done.sales_activity({ status: 'true' })).toBe(true);
    expect(done.sales_activity({ status: 'false' })).toBe(false);
    expect(done.sales_activity({})).toBe(false);
  });
});

describe('server.js', () => {
  function loadServer(invokeTemplate) {
    const logs = [];
    const sandbox = {
      exports: {},
      require: (p) => (p === './lib/closer' ? closer : require(p)),
      $request: { invokeTemplate },
      console: { info: (...a) => logs.push(['info', a.join(' ')]), error: (...a) => logs.push(['error', a.join(' ')]) },
      JSON
    };
    const code = fs.readFileSync(path.join(__dirname, '../server/server.js'), 'utf8');
    vm.runInNewContext(code + '\n;__exports = exports;', sandbox);
    return { handlers: sandbox.__exports, logs };
  }

  it('sends JSON bodies through request templates and logs a summary', async () => {
    const sent = [];
    const { handlers, logs } = loadServer(async (name, opts) => {
      sent.push({ name, opts });
      if (name === 'getDeal') return { response: JSON.stringify({ deal: { id: 42, stage_updated_time: CLOSE }, tasks: [{ id: 1, status: 0 }] }) };
      if (name === 'addNote') return { response: { note: { id: 5 } } };
      return { response: '' };
    });
    await handlers.onDealUpdateHandler(payload());
    expect(sent[0]).toEqual({ name: 'getDeal', opts: { context: { deal_id: 42 } } });
    expect(sent[1].opts.body).toBe('{"task":{"status":1,"completed_date":"' + CLOSE_ISO + '"}}');
    expect(logs[0][0]).toBe('info');
  });

  it('logs and swallows errors', async () => {
    const { handlers, logs } = loadServer(async () => { throw { status: 401 }; });
    await handlers.onDealUpdateHandler(payload());
    expect(logs[0]).toEqual(['error', 'deal-close-activity-closer failed for deal 42: 401']);
    const second = loadServer(async () => ({}));
    await second.handlers.onDealUpdateHandler({ data: { deal: { id: 7 }, changes: { model_changes: { deal_stage_id: [1, 2] } } } });
    expect(second.logs[0][0]).toBe('info');
  });
});
