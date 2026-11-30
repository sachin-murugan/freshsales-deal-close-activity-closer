const fs = require('fs');
const path = require('path');
const vm = require('vm');
const closer = require('../server/lib/closer');

const CLOSE = '2026-11-30T10:00:00Z';

function payload(overrides) {
  const base = {
    event: 'onDealUpdate',
    timestamp: 1796032800,
    iparams: { close_on: 'Won or Lost', appointments_mode: 'End them at the deal close time', add_note: true },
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
    deal: { id: 42, deal_stage_id: 9 },
    deal_stages: [{ id: 9, forecast_type: 'Closed Won' }],
    tasks: [
      { id: 1, status: 0, title: 'Send contract' },
      { id: 2, status: 1, title: 'Already done' }
    ],
    appointments: [
      { id: 10, from_date: '2026-12-02T09:00:00Z', end_date: '2026-12-02T09:30:00Z' },
      { id: 11, from_date: '2026-11-20T09:00:00Z', end_date: '2026-11-20T10:00:00Z' }
    ],
    sales_activities: [
      { id: 20, status: false, title: 'Demo call' },
      { id: 21, status: true, title: 'Logged call' },
      { id: 22, title: 'No status field' }
    ]
  };
}

function fakeApi(body, failures) {
  const calls = [];
  const api = async (name, opts) => {
    calls.push({ name, opts });
    const fail = failures && failures(name, opts);
    if (fail) throw fail;
    return name === 'getDeal' ? body : {};
  };
  return { api, calls };
}

describe('handleDealUpdate', () => {
  it('closes open tasks, upcoming meetings and open sales activities at the close time', async () => {
    const { api, calls } = fakeApi(dealBody());
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.outcome).toBe('won');
    expect(out.closeTime).toBe('2026-11-30T10:00:00.000Z');

    const byName = (n) => calls.filter(c => c.name === n);
    expect(byName('updateTask').map(c => c.opts.context.id)).toEqual([1]);
    expect(byName('updateTask')[0].opts.body).toEqual({ task: { status: 1 } });

    expect(byName('updateAppointment').map(c => c.opts.context.id)).toEqual([10]);
    expect(byName('updateAppointment')[0].opts.body.appointment).toEqual({
      from_date: '2026-11-30T09:30:00.000Z',
      end_date: '2026-11-30T10:00:00.000Z'
    });

    expect(byName('updateSalesActivity').map(c => c.opts.context.id)).toEqual([20]);
    expect(byName('updateSalesActivity')[0].opts.body.sales_activity).toEqual({ status: true, completed_date: '2026-11-30T10:00:00.000Z' });

    const note = byName('addNote')[0].opts.body.note;
    expect(note.targetable_type).toBe('Deal');
    expect(note.targetable_id).toBe(42);
    expect(note.description).toContain('Won on 2026-11-30 10:00 UTC');
    expect(note.description).toContain('1 task, 1 meeting, 1 sales activity');
  });

  it('ignores updates that do not change the stage', async () => {
    const { api, calls } = fakeApi(dealBody());
    const p = payload();
    p.data.changes.model_changes = { amount: [1, 2] };
    expect(await closer.handleDealUpdate(p, api)).toEqual({ skipped: 'no stage change' });
    expect(calls).toHaveLength(0);
  });

  it('ignores moves to open stages without calling the API', async () => {
    const { api, calls } = fakeApi(dealBody());
    const p = payload();
    p.data.associations.deal_stage.forecast_type = 'Open';
    expect((await closer.handleDealUpdate(p, api)).skipped).toBeTruthy();
    expect(calls).toHaveLength(0);
  });

  it('respects the Won-only setting', async () => {
    const { api, calls } = fakeApi(dealBody());
    const p = payload({ iparams: { close_on: 'Won' } });
    p.data.associations.deal_stage.forecast_type = 'Lost';
    expect((await closer.handleDealUpdate(p, api)).skipped).toBeTruthy();
    expect(calls).toHaveLength(0);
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

    const p2 = payload({ iparams: { close_on: 'Won' } });
    delete p2.data.associations;
    expect((await closer.handleDealUpdate(p2, fakeApi(body).api)).skipped).toBeTruthy();
  });

  it('leaves meetings alone when asked to', async () => {
    const { api, calls } = fakeApi(dealBody());
    await closer.handleDealUpdate(payload({ iparams: { appointments_mode: 'Leave them as scheduled' } }), api);
    expect(calls.filter(c => c.name === 'updateAppointment')).toHaveLength(0);
  });

  it('retries a sales activity without the completed date when the field is rejected', async () => {
    const { api, calls } = fakeApi(dealBody(), (name, opts) =>
      name === 'updateSalesActivity' && opts.body.sales_activity.completed_date ? { status: 400 } : null);
    const out = await closer.handleDealUpdate(payload(), api);
    const sa = calls.filter(c => c.name === 'updateSalesActivity');
    expect(sa).toHaveLength(2);
    expect(sa[1].opts.body).toEqual({ sales_activity: { status: true } });
    expect(out.results.find(r => r.kind === 'sales_activity').note).toBe('completed without a completed date');
  });

  it('keeps going when one update fails and lists it in the note', async () => {
    const { api, calls } = fakeApi(dealBody(), (name) => {
      if (name === 'updateTask') return { status: 403 };
      if (name === 'updateSalesActivity') return { status: 500 };
      if (name === 'updateAppointment') return new Error('timeout');
      return null;
    });
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results.filter(r => !r.ok)).toHaveLength(3);
    const note = calls.find(c => c.name === 'addNote').opts.body.note.description;
    expect(note).toContain('Could not close 3 items');
    expect(note).toContain('task 1 (HTTP 403)');
    expect(note).toContain('appointment 10 (timeout)');
  });

  it('adds no note when there was nothing to close', async () => {
    const { api, calls } = fakeApi({ deal: { id: 42 }, tasks: [{ id: 2, status: 1 }] });
    const out = await closer.handleDealUpdate(payload(), api);
    expect(out.results).toHaveLength(0);
    expect(calls.map(c => c.name)).toEqual(['getDeal']);
  });

  it('writes plural counts in the note', () => {
    const results = [
      { kind: 'task', ok: true }, { kind: 'task', ok: true },
      { kind: 'appointment', ok: true }, { kind: 'appointment', ok: true },
      { kind: 'sales_activity', ok: true }, { kind: 'sales_activity', ok: true }
    ];
    expect(closer.summaryNote('lost', new Date(CLOSE), results)).toContain('Lost on 2026-11-30 10:00 UTC.\nAuto-closed: 2 tasks, 2 meetings, 2 sales activities.');
  });
});

describe('helpers', () => {
  it('works out the close time', () => {
    expect(closer.closeTimeOf(payload()).toISOString()).toBe('2026-11-30T10:00:00.000Z');
    const p = payload();
    p.data.deal.stage_updated_time = { value: null };
    expect(closer.closeTimeOf(p).toISOString()).toBe('2026-11-30T10:00:05.000Z');
    const q = payload();
    q.data.deal = { id: 1 };
    expect(closer.closeTimeOf(q).getTime()).toBe(1796032800 * 1000);
    expect(closer.closeTimeOf({ data: { deal: { stage_updated_time: 'not a date' } } })).toBeInstanceOf(Date);
  });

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

  it('decides which records are open', () => {
    const close = new Date(CLOSE);
    expect(closer.isOpenTask({ status: '0' })).toBe(true);
    expect(closer.isOpenTask({ status: 1 })).toBe(false);
    expect(closer.isOpenAppointment({ from_date: '2026-12-01T00:00:00Z' }, close)).toBe(true);
    expect(closer.isOpenAppointment({ end_date: 'garbage' }, close)).toBe(false);
    expect(closer.isOpenSalesActivity({ status: 'false' })).toBe(true);
    expect(closer.isOpenSalesActivity({})).toBe(false);
  });

  it('ends meetings at the close time', () => {
    const close = new Date(CLOSE);
    expect(closer.appointmentTimes({ from_date: '2026-11-30T09:45:00Z', end_date: '2026-11-30T11:00:00Z' }, close))
      .toEqual({ from_date: '2026-11-30T09:45:00.000Z', end_date: '2026-11-30T10:00:00.000Z' });
    expect(closer.appointmentTimes({ from_date: '2026-12-03T09:00:00Z', end_date: '2026-12-03T09:00:00Z' }, close))
      .toEqual({ from_date: '2026-11-30T09:59:00.000Z', end_date: '2026-11-30T10:00:00.000Z' });
    expect(closer.appointmentTimes({ is_allday: true, from_date: '2026-11-28', end_date: '2026-12-05' }, close))
      .toEqual({ from_date: '2026-11-28', end_date: '2026-11-30' });
    expect(closer.appointmentTimes({ is_allday: true, from_date: '2026-12-04', end_date: '2026-12-05' }, close))
      .toEqual({ from_date: '2026-11-30', end_date: '2026-11-30' });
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
      if (name === 'getDeal') return { response: JSON.stringify({ deal: { id: 42 }, tasks: [{ id: 1, status: 0 }] }) };
      if (name === 'addNote') return { response: { note: { id: 5 } } };
      return { response: '' };
    });
    await handlers.onDealUpdateHandler(payload());
    expect(sent[0]).toEqual({ name: 'getDeal', opts: { context: { deal_id: 42 } } });
    expect(sent[1].opts.body).toBe('{"task":{"status":1}}');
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
