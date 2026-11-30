# Auto-close deal activities for Freshsales

A serverless Freshsales (Freshworks CRM) custom app. When a deal moves to a **Won** or **Lost** stage, it closes everything still open on that deal, using the date-time the deal was closed:

| Record | What the app does | Close time used |
|---|---|---|
| **Tasks** (status Open) | Marks them done (`status: 1`). | Freshsales stamps completion with the time of the API call (seconds after the deal closes). The API has no field to backdate it, so the deal note below records the exact close time. |
| **Appointments / meetings** still ending after the close time | Moves the end time to the close time (start too, keeping the meeting's length, if it had not started yet). Freshsales has no "completed" flag on appointments; a meeting counts as done once its end time has passed. | Exact close time. |
| **Sales activities** with *Mark as completed* unticked | Ticks it and sets *Completed date* to the close time. If the account has no *Completed date* field, it is ticked without one. | Exact close time. |

It then adds one note to the deal, for example:

```
Deal closed as Won on 2026-11-30 10:00 UTC.
Auto-closed: 3 tasks, 1 meeting, 2 sales activities.
```

Anything that failed (for example a 403 on another rep's task) is listed in the same note, so nothing fails silently.

## Install

1. Download `deal-close-activity-closer.zip` from the repo root (or from the [v1.0.0 release](https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/releases/tag/v1.0.0)).
2. In the Freshworks developer portal, upload it as a Custom app for Freshsales.
3. Install it in your Freshsales account. Enter your bundle domain and an admin's API key, then pick the settings below.

The zip passes `fdk validate` (FDK 10.1.10, Node 24) with 0 platform and 0 lint errors. Its unit-test coverage is above the 80% marketplace gate.

## When it runs

`onDealUpdate`, only when the update changed `deal_stage_id` and the new stage's forecast type is Won or Lost (as chosen in the settings). The close time is the deal's `stage_updated_time` (the date-time Freshsales recorded the stage change). `closed_date` is only a date, so it is not used for the time. Moving a deal back to an open stage does nothing; closing it again only touches what is open at that point.

## Installation settings

| Setting | Notes |
|---|---|
| Freshsales domain | e.g. `acme.myfreshworks.com` |
| API key | An admin's key, so the app can update activities owned by every rep. Secure iparam. |
| Close activities when a deal is | Won or Lost (default), Won, or Lost. |
| Upcoming meetings | *End them at the deal close time* (default) or *Leave them as scheduled*. Ending a meeting changes its times, and attendees may get an updated invite. |
| Add a summary note to the deal | On by default. |

## Freshsales API usage

| Template | Endpoint |
|---|---|
| `getDeal` | `GET /crm/sales/api/deals/:id?include=tasks,appointments,sales_activities,deal_stage` |
| `updateTask` | `PUT /crm/sales/api/tasks/:id` `{ task: { status: 1 } }` |
| `updateAppointment` | `PUT /crm/sales/api/appointments/:id` `{ appointment: { from_date, end_date } }` |
| `updateSalesActivity` | `PUT /crm/sales/api/sales_activities/:id` `{ sales_activity: { status: true, completed_date } }` |
| `addNote` | `POST /crm/sales/api/notes` |

`/api/tasks` and `/api/appointments` only list the API key owner's own records, so the app reads the deal's activities through the deal itself. One closed deal costs 1 read, 1 write per open item, and 1 note. Updates run 4 at a time to stay inside the 20-second serverless limit.

## Develop

```
npm install                  # vitest, for fdk's unit-test step
npx vitest run --coverage    # tests for server/lib/closer.js and server.js
fdk validate
fdk pack                     # dist/<app>.zip for the custom app upload
```

FDK 10 / Node 24 (the developer portal requires it).

```
manifest.json            platform 3.0, deal onDealUpdate event, request templates
config/iparams.json      installation settings
config/requests.json     request templates
server/server.js         event handler: wires $request to the logic
server/lib/closer.js     all logic (no Freshworks globals; unit tested)
tests/closer.test.js
```

## Known limits

* Task completion time cannot be backdated through the API (see the table).
* Deals created directly in a Won or Lost stage (`onDealCreate`) are not handled.
* If the deal's `include` returns only part of a very long activity list, the rest stays open. Not yet verified on a live account with hundreds of activities.
