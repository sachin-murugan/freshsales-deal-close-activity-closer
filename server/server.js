const closer = require('./lib/closer');

/** Calls a request template from config/requests.json and returns the parsed JSON body. */
async function api(name, options) {
  const opts = { context: (options && options.context) || {} };
  if (options && options.body) opts.body = JSON.stringify(options.body);
  const res = await $request.invokeTemplate(name, opts);
  const raw = res && res.response;
  return typeof raw === 'string' && raw ? JSON.parse(raw) : (raw || {});
}

exports = {
  onDealUpdateHandler: async function (payload) {
    try {
      const summary = await closer.handleDealUpdate(payload, api);
      console.info('deal-close-activity-closer', JSON.stringify(summary));
    } catch (err) {
      const dealId = payload && payload.data && payload.data.deal && payload.data.deal.id;
      console.error('deal-close-activity-closer failed for deal ' + dealId + ': ' + ((err && (err.status || err.message)) || err));
    }
  }
};

// The FDK sandbox reads `exports` and has no `module`; under Node (unit tests) expose the same handlers.
if (typeof module !== 'undefined') module.exports = exports;
