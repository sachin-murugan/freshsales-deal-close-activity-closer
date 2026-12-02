# Auto-close deal activities for Freshsales

A serverless Freshsales (Freshworks CRM) custom app. When a deal moves to a **Won** or **Lost** stage, it marks everything still open on that deal as completed, at the date-time the deal was closed:

| Record | What the app does |
|---|---|
| **Tasks** not completed | `status: 1`, `completed_date` = close time. |
| **Meetings** (appointments) not completed, past or upcoming | `status: 1`, `completed_date` = close time. Start and end times are left as they are. |
| **Sales activities** of every type with *Mark as completed* unticked (or missing) | `status: true`, `completed_date` = close time. |

If an account rejects `completed_date` (HTTP 400), the record is completed without it. After the updates the app reads the deal again and only counts records that Freshsales really completed. Freshsales can accept an update and still leave a sales activity open (seen when a sales activity type does not have *Mark as completed* enabled); those are listed as not completed.

In Freshsales, the default activity types (Task, Meeting, Phone, Email, Chat, SMS, Reminder) are not stored as sales activities: tasks and meetings are their own records, which the app completes as above.

It then adds one note to the deal, for example:

```
Deal closed as Won on 2026-11-30 10:00 UTC.
Marked completed: 3 tasks, 1 meeting, 2 sales activities.
Could not complete 1 item: sales_activity 1234567890 (Freshsales ignored the completed flag; check that this sales activity type has "Mark as completed" enabled).
```

## Install

**New here? See the [step-by-step how-to with pictures and a 1-minute video](docs/how-to/README.md).**

![How-to walkthrough](docs/how-to/howto.gif)

1. Download `deal-close-activity-closer.zip` from the repo root (or from the [latest release](https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/releases/latest)).
2. In the Freshworks developer portal, upload it as a Custom app for Freshsales.
3. Install it in your Freshsales account. Enter your bundle domain and an admin's API key, then pick the settings below.

The zip passes `fdk validate` (FDK 10.1.10, Node 24) with 0 platform and 0 lint errors. Its unit-test coverage is above the 80% marketplace gate.

## When it runs

`onDealUpdate`, when the update changed the deal's stage, pipeline or close date (any changed field whose name contains `stage`, `pipeline`, `closed_date`, `won` or `lost`), or when the event carries no change details. The app then reads the deal and acts only if its **current** stage's forecast type is Won or Lost (as chosen in the settings); the stage in the event payload is used only if the read has none. Moving a deal back to an open stage does nothing; closing it again, or changing the close date of a closed deal, only touches what is open at that point.

Every run logs one line, `deal-close-activity-closer {...}`, in the app's serverless logs: what was completed or, for a skipped event, `skipped`, the changed fields (`changed`) and the stage it saw.

**Close time.** The deal's `stage_updated_time`: the moment it was marked Won or Lost. When you mark a deal Won without picking a date in the popup, Freshsales sets `closed_date` (a date only) to that day, so the close time is exactly when you marked it. If you pick a different date in the popup, the app uses that date at the time of day the deal was marked (UTC). A `closed_date` within ±14 hours of the stage change counts as the same day, so time zones never shift the close time by a day.

## Installation settings

| Setting | Notes |
|---|---|
| Freshsales domain | e.g. `acme.myfreshworks.com` |
| API key | An admin's key, so the app can update activities owned by every rep. Secure iparam. |
| Close activities when a deal is | Won or Lost (default), Won, or Lost. |
| Add a summary note to the deal | On by default. |

## Freshsales API usage

| Template | Endpoint |
|---|---|
| `getDeal` | `GET /crm/sales/api/deals/:id?include=tasks,appointments,sales_activities,deal_stage` |
| `updateTask` | `PUT /crm/sales/api/tasks/:id` `{ task: { status: 1, completed_date } }` |
| `updateAppointment` | `PUT /crm/sales/api/appointments/:id` `{ appointment: { status: 1, completed_date } }` |
| `updateSalesActivity` | `PUT /crm/sales/api/sales_activities/:id` `{ sales_activity: { status: true, completed_date } }` |
| `addNote` | `POST /crm/sales/api/notes` |

`/api/tasks` and `/api/appointments` only list the API key owner's own records, so the app reads the deal's activities through the deal itself. One closed deal costs 2 reads (before and after), 1 write per open item (2 if `completed_date` is rejected), and 1 note. Updates run 4 at a time to stay inside the 20-second serverless limit.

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

* Deals created directly in a Won or Lost stage (`onDealCreate`) are not handled.
* If the deal's `include` returns only part of a very long activity list, the rest stays open. Not yet verified on a live account with hundreds of activities.

## Privacy and terms

[Privacy policy](PRIVACY.md) · [Terms of service](TERMS.md) · Support: sachin.a.murugan@gmail.com or [open an issue](https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/issues).
