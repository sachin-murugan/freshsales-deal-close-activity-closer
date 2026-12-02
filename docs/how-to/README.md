# How to install and use the app

A one-minute walkthrough: get the app from GitHub, install it in Freshsales, and see what happens when a deal is closed.

![Walkthrough](howto.gif)

[Watch the MP4 version](howto.mp4) (81 s, 1280×720).

Screens after step 1 are illustrations with sample data (a made-up "Acme Corp" deal and `yourcompany.myfreshworks.com`). No real account, domain or API key is shown.

## Live install video

[![Live install walkthrough: upload the zip and install the app in Freshsales](live-install-walkthrough-poster.jpg)](live-install-walkthrough.mp4)

**[Watch the live install walkthrough (MP4, 97 s)](live-install-walkthrough.mp4)**: real Freshsales screens, done the way a person would: open the CRM by its URL, Admin Settings, Marketplace Apps, upload the zip in the Developer Portal, install it, copy the domain from the address bar and the API key from Personal settings › API. Account names, domain, emails and the API key are masked.

---

## Step 1: Download the app zip from GitHub

Open the repo's [Releases](https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/releases/latest) page and download `deal-close-activity-closer.zip` from **Assets**.

![Step 1](01-download.png)

## Step 2: Upload it as a custom app

In the Freshworks developer portal, open **Custom apps → New custom app**, choose Freshsales and upload the zip. To update an installed app, upload the zip as a new version of the same custom app.

![Step 2](02-upload.png)

## Step 3: Install it in Freshsales

In Freshsales, go to **Admin settings → Marketplace apps → Custom apps** and install the app.

- **Freshsales domain**: your bundle domain, e.g. `yourcompany.myfreshworks.com`.
- **API key**: an admin's key (Profile settings → API settings), so the app can close every rep's activities.
- **Close activities when a deal is**: Won or Lost (default), Won, or Lost.
- **Add a summary note to the deal**: on by default.

![Step 3](03-install.png)

## Step 4: Let custom activity types be completed

Freshsales ignores "completed" on a custom sales activity type unless its fields allow it. For each custom type (for example "Cafe Visit"), turn on:

- **Mark as completed**: without it, the deal note lists the activity under "Could not complete".
- **Completed date**: without it, the activity is completed but dated a few seconds after the close.

![Step 4](04-activity-types.png)

## Step 5: Mark a deal Won (or Lost)

Use the deal's Won / Lost buttons as usual. The closed date in the popup is optional: leave it empty and the close time is the moment you clicked; pick a date and the app uses that date.

![Step 5](05-mark-won.png)

## Step 6: Everything open is marked completed

Within a few seconds every open task, meeting and sales activity on the deal is completed at the close time, and a note on the deal says what was closed.

![Step 6](06-result.png)

## If something stays open

![Troubleshooting](07-troubleshooting.png)

| You see | Fix |
|---|---|
| Note says "Could not complete … Mark as completed" | Turn on **Mark as completed** for that activity type (step 4). |
| Completed time a few seconds after the close | Turn on **Completed date** for that type (step 4). |
| "HTTP 403" in the note | Reinstall with an **admin's** API key (step 3). |
| Nothing happened | Make sure the latest zip is installed (step 2). The app's **Logs** in the developer portal show one line per deal change, with the reason when it skips. |

---

### Regenerating these images and the video

The walkthrough is a static page (`source/walkthrough.html`) recorded with Playwright (`source/record.js`):

```
npm i playwright@1.49.1
node source/record.js --rehearse   # checks every element the script clicks
node source/record.js              # writes out/steps/*.png and out/howto.webm
ffmpeg -i out/howto.webm -c:v libx264 -pix_fmt yuv420p -crf 23 -movflags +faststart howto.mp4
ffmpeg -i out/howto.webm -vf "fps=8,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" howto.gif
```
