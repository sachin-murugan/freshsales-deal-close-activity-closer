# Handoff notes

Context carried over from earlier local Claude Code sessions (Nov–Dec 2026), for cloud sessions.

## What this is
Freshsales custom app (serverless, `onDealUpdate` in the `deal` module). When a deal moves to Won or Lost it marks the deal's open tasks, appointments and sales activities completed, and can add a summary note.

## State
- Released: v1.0.0, v1.1.0, v1.2.0 (zip attached to each GitHub release).
- `main` has the v1.2.0 code, the how-to docs (images, GIF, video) and PR #3 (Marketplace prep).
- Branch `feat/marketplace-submission` has one more commit, `f2a7c9e` "Repack with FDK 10 for Marketplace submission". It is pushed but **not merged into `main`**.
- Open: v1.2.0 is not uploaded to the Freshworks developer portal yet (owner does that by hand). Marketplace submission status is unconfirmed.
- Test deals from earlier testing are still in the owner's CRM.

## Tooling
- FDK 10.1.10 on Node 24.22.2, platform-version 3.0. Commands: `fdk validate`, `fdk pack`, `fdk run`.
- Unit tests: `npx vitest run` (23 tests). Marketplace needs >= 80% coverage; `fdk pack` also checks local-run coverage.
- `fdk validate` reports 4 complexity warnings (functions over FDK's limit of 7). They do not block packing.

## Rules learned the hard way
- FDK sandbox: no `module.` and no `== null` / `!= null` in `server/`. Export with `Object.assign(exports, {...})`; `module.exports` crashes at runtime with `ReferenceError: module is not defined`, and validate does not catch it.
- `config/requests.json`: host `<%= iparam.domain %>`, header `Token token=<%= iparam.api_key %>`. Never ship a `protocol` key or localhost host (only added temporarily for a local mock).
- Local test: Freshsales never sends real events to `fdk run`. Use the simulator on port 10001: POST the payload to `/web/events/onDealUpdate?module=deal`, then POST `/event/execute?name=onDealUpdate&module=deal`.
- Don't log full Freshsales responses (fixed in `server/lib/closer.js`).

## Freshsales API behaviour
- Tasks and appointments complete with `status: 1` + `completed_date`; sales activities with `status: true` + `completed_date`.
- A custom sales activity type ignores `status` unless its "Mark as completed" field is enabled, and ignores `completed_date` (stamps "now") unless its "Completed date" field is enabled. The app verifies by re-reading and reports records still open.
- `closed_date` is a date only; `stage_updated_time` is the exact Won/Lost moment. The app decides Won/Lost from the deal's current stage (GET deal), not the event payload alone.
- On a 400 when closing, the app retries with `status` only.

## Secrets
Not in this repo: `.fdk/` (local store with domain and API key), logs, `investigation/`. Set the Freshsales domain and an admin API key yourself when testing.
