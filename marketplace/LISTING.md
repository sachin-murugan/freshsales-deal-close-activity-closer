# Marketplace listing draft (Freshworks App, Free)

**Name:** Deal Activity Closer  (2 to 3 words, no "Freshsales"/"Freshworks")

**Short description (≤100 chars):** Completes a deal's open tasks, meetings and sales activities when it is marked Won or Lost.

**Overview:**
Closing a deal should close the work around it. Deal Activity Closer watches your deals and, the moment a deal is marked Won or Lost, marks all of its open tasks, meetings and sales activities as completed, stamped with the deal's close date-time.

- Completes open tasks, meetings and every sales activity type, including custom types such as "Site Visit".
- Uses the exact moment the deal was closed; if you pick a closed date in the Won/Lost popup, that date is used.
- Choose the trigger: Won, Lost, or both.
- Adds a note to the deal listing what was completed and anything Freshsales would not complete, so nothing fails silently.
- Works for every rep's activities when installed with an admin's API key.

Example: a rep marks "Acme Corp – Annual plan" as Won on Friday at 4:10 PM. The follow-up call task, Monday's demo meeting and a pending site visit are completed at 4:10 PM, and the deal gets a note with the summary. Pipelines and activity reports stay clean without anyone tidying up by hand.

Install it from Marketplace Apps, enter your domain and an admin API key, and close your next deal.

**Categories:** Productivity › Workflow automation; Sales › Pipeline management  (pick the closest available)

**Installation instructions:**
1. Copy your Freshsales domain from the browser address bar (for example `yourcompany.myfreshworks.com`, without `https://` and without `/crm/...`).
2. Copy an admin's API key: profile picture › Personal settings › API.
3. Paste both into the installation form, choose Won, Lost or both, and click Install.
4. For custom sales activity types, turn on "Mark as completed" and "Completed date" in the activity type's fields so the app can complete them.
5. Mark a deal Won or Lost. Its open activities are completed within a few seconds and a note is added to the deal.

**Support email:** sachin.a.murugan@gmail.com  · **Alternate email:** sachin.a.murugan@gmail.com
**Support URL:** https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/issues
**Privacy policy:** https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/blob/main/PRIVACY.md
**Terms of service:** https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/blob/main/TERMS.md
**Video:** https://youtu.be/dgxOSY-Zofc

## Privacy and security questionnaire
| Question | Answer |
|---|---|
| End-user data collected | None stored. At run time the app reads the deal's stage/close time and its tasks, meetings and sales activities (IDs, status, dates) to complete them. |
| Purpose | Mark the closed deal's open activities as completed and add a summary note. |
| Where stored (countries) | Not stored by the app. Installation settings are stored by Freshworks in the customer's Freshworks data centre. |
| Third-party sharing | None. Only domain called: the customer's own `*.myfreshworks.com` account. |
| Encrypted at rest / in transit | No app-side storage. In transit: HTTPS via the Freshworks request method; API key is a secure iparam. |
| Accessible through logs / exportable | Logs hold only deal ID and counts; no personal data, no API key. Not exportable by the publisher. |
| OWASP standards | Yes. |
| Deleted on uninstall | Yes. Nothing is retained by the app; Freshworks removes the installation settings. |
| Custom retention on request | Not applicable (no data retained). |
| EEA data transfer | No data leaves the customer's Freshworks account. |
