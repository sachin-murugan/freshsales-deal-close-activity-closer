# How to install and use: Auto-close deal activities

![How-to walkthrough](how-to.gif)

A 30-second walkthrough. Full quality: [how-to.mp4](how-to.mp4). The screens are simplified illustrations of each step, not screenshots, so no real account data appears. Labels in the developer portal and Freshsales admin may differ slightly from yours.

| | Step | What to do |
|---|---|---|
| ![](step-0.png) | **What it does** | Mark a deal Won or Lost, and every open task, meeting and sales activity on it is marked completed at the moment the deal closed. |
| ![](step-1.png) | **1. Download** | Open the [latest release](https://github.com/sachin-murugan/freshsales-deal-close-activity-closer/releases/latest) and download `deal-close-activity-closer.zip`. Don't unzip it. |
| ![](step-2.png) | **2. Upload** | In the Freshworks developer portal, create a custom app for Freshsales and upload the zip. For an update, upload it as a new version of the same app. A custom app is only visible to the account it's published to. |
| ![](step-3.png) | **3. Install** | Freshsales › Admin settings › Marketplace apps › Custom apps › Install. Enter your `…myfreshworks.com` domain and an admin's API key (Profile settings › API settings). |
| ![](step-4.png) | **4. Activity types** | Admin settings › Sales activities: for each type you use (default or custom, e.g. Cafe Visit), enable **Mark as completed** and **Completed date**. Tasks and meetings need nothing. |
| ![](step-5.png) | **5. Close a deal** | Mark it Won or Lost. Leave the date blank to use the exact moment you clicked, or pick a date to use that day. |
| ![](step-6.png) | **6. Check** | Within seconds, open items are completed and stamped with the close time, and a summary note is added. Items already completed are left alone. |
| ![](step-7.png) | **7. Troubleshoot** | "Could not complete" in the note → do step 4 for that type. No note → check the newest zip is installed, the Won/Lost setting, and the app's logs in the developer portal. |

## Regenerating these images

The frames are drawn from [`frames.html`](frames.html). To re-render after editing it (Playwright and ffmpeg needed):

```
node render.js            # writes step-0.png … step-7.png
# then stitch with ffmpeg (xfade between frames) into how-to.mp4 and how-to.gif
```
