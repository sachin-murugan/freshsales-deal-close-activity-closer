'use strict';
/*
 * Closes a deal's open sales activities when the deal moves to a Won or Lost stage.
 * No Freshworks globals here: the caller passes an `api(templateName, options)` function,
 * so the same code runs under fdk and in the unit tests.
 */

const CONCURRENCY = 4;
const MINUTE_MS = 60 * 1000;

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

/** True when this update moved the deal to a different stage. */
function stageChanged(payload) {
  const changes = (payload.data && payload.data.changes && payload.data.changes.model_changes) || {};
  return Object.prototype.hasOwnProperty.call(changes, 'deal_stage_id');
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

/**
 * The moment the deal was closed. stage_updated_time is the date-time Freshsales recorded the
 * stage change; closed_date is only a date, so it is the last resort. Falls back to the event time.
 */
function closeTimeOf(payload) {
  const deal = (payload.data && payload.data.deal) || {};
  const stamp = fieldValue(deal.stage_updated_time) || fieldValue(deal.updated_at);
  const parsed = stamp ? new Date(stamp) : null;
  if (parsed && !isNaN(parsed.getTime())) return parsed;
  if (payload.timestamp) return new Date(Number(payload.timestamp) * 1000);
  return new Date();
}

function isOpenTask(task) {
  return Number(task.status) === 0;
}

/** Appointments have no completed flag: one is still open while its end time is after the close time. */
function isOpenAppointment(appt, closeTime) {
  const end = new Date(appt.end_date || appt.from_date);
  return !isNaN(end.getTime()) && end.getTime() > closeTime.getTime();
}

/** Only sales activities that carry the "Mark as completed" field and have it unticked. */
function isOpenSalesActivity(activity) {
  return activity.status === false || activity.status === 'false';
}

function toDateOnly(date) {
  return date.toISOString().slice(0, 10);
}

/** New times for an appointment so that it ends at the close time and keeps its length where it can. */
function appointmentTimes(appt, closeTime) {
  if (appt.is_allday) {
    const day = toDateOnly(closeTime);
    const from = appt.from_date && String(appt.from_date).slice(0, 10) < day ? String(appt.from_date).slice(0, 10) : day;
    return { from_date: from, end_date: day };
  }
  const from = new Date(appt.from_date);
  const end = new Date(appt.end_date);
  if (from.getTime() < closeTime.getTime()) {
    return { from_date: from.toISOString(), end_date: closeTime.toISOString() };
  }
  const length = Math.max(end.getTime() - from.getTime(), MINUTE_MS);
  return { from_date: new Date(closeTime.getTime() - length).toISOString(), end_date: closeTime.toISOString() };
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

async function attempt(kind, id, fn) {
  try {
    const note = await fn();
    return { kind, id, ok: true, note: typeof note === 'string' ? note : '' };
  } catch (err) {
    return { kind, id, ok: false, note: errorText(err) };
  }
}

function closeTask(api, task) {
  return attempt('task', task.id, () => api('updateTask', { context: { id: task.id }, body: { task: { status: 1 } } }));
}

function closeAppointment(api, appt, closeTime) {
  return attempt('appointment', appt.id, () =>
    api('updateAppointment', { context: { id: appt.id }, body: { appointment: appointmentTimes(appt, closeTime) } }));
}

function closeSalesActivity(api, activity, closeTime) {
  return attempt('sales_activity', activity.id, async () => {
    const id = activity.id;
    try {
      await api('updateSalesActivity', { context: { id }, body: { sales_activity: { status: true, completed_date: closeTime.toISOString() } } });
      return '';
    } catch (err) {
      if (!err || err.status !== 400) throw err;
      // Accounts without the "Completed date" field reject it; complete the activity without the stamp.
      await api('updateSalesActivity', { context: { id }, body: { sales_activity: { status: true } } });
      return 'completed without a completed date';
    }
  });
}

function plural(n, word) {
  return n + ' ' + word + (n === 1 ? '' : 's');
}

function summaryNote(outcome, closeTime, results) {
  const done = (kind) => results.filter(r => r.kind === kind && r.ok).length;
  const failed = results.filter(r => !r.ok);
  const lines = [
    'Deal closed as ' + (outcome === 'won' ? 'Won' : 'Lost') + ' on ' + closeTime.toISOString().replace('T', ' ').slice(0, 16) + ' UTC.',
    'Auto-closed: ' + [plural(done('task'), 'task'), plural(done('appointment'), 'meeting'), done('sales_activity') + (done('sales_activity') === 1 ? ' sales activity' : ' sales activities')].join(', ') + '.'
  ];
  if (failed.length) lines.push('Could not close ' + plural(failed.length, 'item') + ': ' + failed.map(f => f.kind + ' ' + f.id + ' (' + f.note + ')').join('; ') + '.');
  return lines.join('\n');
}

/**
 * Handles one onDealUpdate payload. Returns a summary object (also useful for logs and tests).
 * @param {object} payload  onDealUpdate payload
 * @param {function} api    async (templateName, { context, body }) => parsed JSON response
 */
async function handleDealUpdate(payload, api) {
  const iparams = payload.iparams || {};
  const dealId = payload.data && payload.data.deal && payload.data.deal.id;
  if (!dealId || !stageChanged(payload)) return { skipped: 'no stage change' };

  let outcome = outcomeFromPayload(payload);
  const known = outcome !== null || Boolean(payload.data.associations && payload.data.associations.deal_stage);
  if (known && !wantsOutcome(iparams.close_on, outcome)) return { skipped: 'stage is not a selected closed outcome' };

  const body = await api('getDeal', { context: { deal_id: dealId } });
  if (!known) outcome = outcomeFromDealResponse(body);
  if (!wantsOutcome(iparams.close_on, outcome)) return { skipped: 'stage is not a selected closed outcome' };

  const closeTime = closeTimeOf(payload);
  const endMeetings = String(iparams.appointments_mode || '').toLowerCase().indexOf('leave') !== 0;
  const jobs = [];
  (body.tasks || []).filter(isOpenTask).forEach(t => jobs.push(() => closeTask(api, t)));
  if (endMeetings) {
    (body.appointments || []).filter(a => isOpenAppointment(a, closeTime)).forEach(a => jobs.push(() => closeAppointment(api, a, closeTime)));
  }
  (body.sales_activities || []).filter(isOpenSalesActivity).forEach(s => jobs.push(() => closeSalesActivity(api, s, closeTime)));

  const results = await runLimited(jobs, job => job());
  const addNote = iparams.add_note !== false && iparams.add_note !== 'false';
  const summary = { dealId, outcome, closeTime: closeTime.toISOString(), results };
  if (addNote && results.length) {
    const note = await attempt('note', dealId, () =>
      api('addNote', { body: { note: { description: summaryNote(outcome, closeTime, results), targetable_type: 'Deal', targetable_id: dealId } } }));
    summary.note = note;
  }
  return summary;
}

Object.assign(exports, {
  handleDealUpdate,
  appointmentTimes,
  closeTimeOf,
  outcomeOf,
  outcomeFromDealResponse,
  stageChanged,
  summaryNote,
  wantsOutcome,
  isOpenAppointment,
  isOpenSalesActivity,
  isOpenTask
});
