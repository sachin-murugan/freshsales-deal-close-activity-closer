'use strict';
/*
 * Marks a deal's open tasks, meetings and sales activities as completed when the deal moves to a
 * Won or Lost stage. No Freshworks globals here: the caller passes an `api(templateName, options)`
 * function, so the same code runs under fdk and in the unit tests.
 */

const CONCURRENCY = 4;
const HOUR_MS = 60 * 60 * 1000;
const IGNORED = 'Freshsales ignored the completed flag; check that this sales activity type has "Mark as completed" enabled';

/** How each record type is read from GET /deals/:id, checked and completed. */
const KINDS = [
  { kind: 'task', list: 'tasks', template: 'updateTask', key: 'task', done: 1, isDone: r => Number(r.status) === 1 },
  { kind: 'appointment', list: 'appointments', template: 'updateAppointment', key: 'appointment', done: 1, isDone: r => Number(r.status) === 1 },
  { kind: 'sales_activity', list: 'sales_activities', template: 'updateSalesActivity', key: 'sales_activity', done: true, isDone: r => r.status === true || r.status === 'true' }
];

function fieldValue(field) {
  if (field && typeof field === 'object' && 'value' in field) return field.value;
  return field;
}

function outcomeOf(forecastType) {
  const text = String(forecastType || '').toLowerCase();
  if (text.includes('won')) return 'won';
  if (text.includes('lost')) return 'lost';
  return null;
}

// Changes that can mean "this deal was just closed". The UI's Won/Lost popup may not report the
// stage under deal_stage_id alone, so any stage, pipeline or close-date change counts.
const TRIGGER_KEY = /stage|pipeline|closed_date|won|lost/i;

function changedKeys(payload) {
  const changes = payload.data && payload.data.changes && payload.data.changes.model_changes;
  return changes && typeof changes === 'object' ? Object.keys(changes) : null;
}

/** True when this update may have closed the deal. Events without change details are checked too. */
function stageChanged(payload) {
  const keys = changedKeys(payload);
  return !keys || keys.some(k => TRIGGER_KEY.test(k));
}

/** 'won' | 'lost' | null, from the stage in the event payload. */
function outcomeFromPayload(payload) {
  const assoc = (payload.data && payload.data.associations) || {};
  return outcomeOf(assoc.deal_stage && assoc.deal_stage.forecast_type);
}

/** 'won' | 'lost' | null, from GET /api/deals/:id?include=deal_stage. */
function outcomeFromDealResponse(body) {
  const deal = body.deal || {};
  const stage = (body.deal_stages || []).find(s => String(s.id) === String(deal.deal_stage_id));
  return outcomeOf(stage && stage.forecast_type);
}

function wantsOutcome(setting, outcome) {
  if (!outcome) return false;
  const choice = String(setting || 'Won or Lost').toLowerCase();
  if (choice === 'won') return outcome === 'won';
  if (choice === 'lost') return outcome === 'lost';
  return true;
}

function toDateOnly(date) {
  return date.toISOString().slice(0, 10);
}

function validDate(value) {
  const parsed = value ? new Date(value) : null;
  return parsed && !isNaN(parsed.getTime()) ? parsed : null;
}

/** The moment the stage changed: from the deal, then the event payload, then the event time. */
function stageTimeOf(deal, payload) {
  const fromEvent = (payload.data && payload.data.deal) || {};
  const stamp = validDate(fieldValue(deal.stage_updated_time)) ||
    validDate(fieldValue(fromEvent.stage_updated_time)) || validDate(fieldValue(fromEvent.updated_at));
  if (stamp) return stamp;
  return payload.timestamp ? new Date(Number(payload.timestamp) * 1000) : new Date();
}

/**
 * The close time. stage_updated_time is when the deal was marked Won/Lost; Freshsales fills
 * closed_date (a date only) with that day unless the user picked another date in the popup.
 * A closed_date within ±14h of the stage change is the same day in some time zone, so the stage
 * time is kept; any other closed_date is used at the stage change's UTC time of day.
 */
function closeTimeOf(deal, payload) {
  const stageTime = stageTimeOf(deal || {}, payload);
  const closed = String(fieldValue((deal || {}).closed_date) || '').slice(0, 10);
  const sameDay = [-14, 0, 14].map(h => toDateOnly(new Date(stageTime.getTime() + h * HOUR_MS)));
  if (!/^\d{4}-\d{2}-\d{2}$/.test(closed) || sameDay.includes(closed)) return stageTime;
  return validDate(closed + 'T' + stageTime.toISOString().slice(11)) || stageTime;
}

async function runLimited(items, worker) {
  const results = new Array(items.length);
  let next = 0;
  async function lane() {
    for (let i = next++; i < items.length; i = next++) {
      results[i] = await worker(items[i]);
    }
  }
  const lanes = [];
  for (let n = 0; n < Math.min(CONCURRENCY, items.length); n++) lanes.push(lane());
  await Promise.all(lanes);
  return results;
}

function errorText(err) {
  const status = err && err.status;
  return status ? 'HTTP ' + status : String((err && err.message) || err);
}

/** Marks one record completed at the close time; retries without the date if the account rejects it. */
async function closeRecord(api, spec, record, closeTime) {
  const send = (fields) => api(spec.template, { context: { id: record.id }, body: { [spec.key]: fields } });
  const result = { kind: spec.kind, id: record.id, ok: true, note: '' };
  try {
    await send({ status: spec.done, completed_date: closeTime.toISOString() });
  } catch (err) {
    if (!err || err.status !== 400) return Object.assign(result, { ok: false, note: errorText(err) });
    try {
      await send({ status: spec.done });
      result.note = 'completed without a completed date';
    } catch (retryErr) {
      return Object.assign(result, { ok: false, note: errorText(retryErr) });
    }
  }
  return result;
}

/** Re-reads the deal and flags any record Freshsales accepted but did not actually complete. */
async function verify(api, dealId, results) {
  if (!results.some(r => r.ok)) return;
  // A failed re-read keeps the update results as they are.
  const body = await api('getDeal', { context: { deal_id: dealId } }).catch(() => ({}));
  KINDS.forEach(spec => {
    (body[spec.list] || []).filter(r => !spec.isDone(r)).forEach(r => {
      const hit = results.find(x => x.ok && x.kind === spec.kind && String(x.id) === String(r.id));
      if (hit) Object.assign(hit, { ok: false, note: spec.kind === 'sales_activity' ? IGNORED : 'Freshsales ignored the completed flag' });
    });
  });
}

function plural(n, word) {
  return n + ' ' + word + (n === 1 ? '' : 's');
}

function summaryNote(outcome, closeTime, results) {
  const done = (kind) => results.filter(r => r.kind === kind && r.ok).length;
  const failed = results.filter(r => !r.ok);
  const activities = done('sales_activity');
  const lines = [
    'Deal closed as ' + (outcome === 'won' ? 'Won' : 'Lost') + ' on ' + closeTime.toISOString().replace('T', ' ').slice(0, 16) + ' UTC.',
    'Marked completed: ' + [plural(done('task'), 'task'), plural(done('appointment'), 'meeting'), activities + (activities === 1 ? ' sales activity' : ' sales activities')].join(', ') + '.'
  ];
  if (failed.length) lines.push('Could not complete ' + plural(failed.length, 'item') + ': ' + failed.map(f => f.kind + ' ' + f.id + ' (' + f.note + ')').join('; ') + '.');
  return lines.join('\n');
}

function dealIdOf(payload) {
  return payload.data && payload.data.deal && payload.data.deal.id;
}

/**
 * Reads the deal and returns { body, outcome }, or { skipped } when it is not a selected closed
 * outcome. The deal's current stage decides; the payload's stage is only used if the read has none.
 */
async function closedDeal(payload, api, dealId) {
  const body = await api('getDeal', { context: { deal_id: dealId } });
  const outcome = outcomeFromDealResponse(body) || outcomeFromPayload(payload);
  if (!wantsOutcome((payload.iparams || {}).close_on, outcome)) {
    return { skipped: 'stage is not a selected closed outcome', stage: outcome || 'open' };
  }
  return { body, outcome };
}

async function addSummaryNote(api, dealId, outcome, closeTime, results) {
  try {
    await api('addNote', { body: { note: { description: summaryNote(outcome, closeTime, results), targetable_type: 'Deal', targetable_id: dealId } } });
    return { kind: 'note', id: dealId, ok: true };
  } catch (err) {
    return { kind: 'note', id: dealId, ok: false, note: errorText(err) };
  }
}

function wantsNote(iparams) {
  const value = (iparams || {}).add_note;
  return value !== false && value !== 'false';
}

/**
 * Handles one onDealUpdate payload. Returns a summary object (also useful for logs and tests).
 * @param {object} payload  onDealUpdate payload
 * @param {function} api    async (templateName, { context, body }) => parsed JSON response
 */
async function handleDealUpdate(payload, api) {
  const dealId = dealIdOf(payload);
  // changed: which fields the event reported, so skipped runs can be diagnosed from the app logs.
  const changed = changedKeys(payload);
  if (!dealId || !stageChanged(payload)) return { skipped: 'no stage change', dealId, changed };
  const found = await closedDeal(payload, api, dealId);
  if (found.skipped) return Object.assign(found, { dealId, changed });

  const { body, outcome } = found;
  const closeTime = closeTimeOf(body.deal, payload);
  const jobs = [];
  KINDS.forEach(spec => (body[spec.list] || []).filter(r => !spec.isDone(r)).forEach(r => jobs.push(() => closeRecord(api, spec, r, closeTime))));
  const results = await runLimited(jobs, job => job());
  await verify(api, dealId, results);

  const summary = { dealId, outcome, closeTime: closeTime.toISOString(), results };
  if (wantsNote(payload.iparams) && results.length) summary.note = await addSummaryNote(api, dealId, outcome, closeTime, results);
  return summary;
}

Object.assign(exports, {
  handleDealUpdate,
  closeTimeOf,
  outcomeOf,
  outcomeFromDealResponse,
  stageChanged,
  summaryNote,
  wantsOutcome,
  KINDS
});
