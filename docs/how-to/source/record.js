'use strict';
// Builds the how-to media from walkthrough.html: PNG per step (out/steps/) and a narrated-by-subtitles
// screen recording (out/howto.webm). Usage: node record.js [--rehearse]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const URL = 'file://' + path.join(__dirname, 'walkthrough.html');
const OUT = path.join(__dirname, 'out');
const REHEARSAL = process.argv.includes('--rehearse');
const VIEW = { width: 1280, height: 720 };

async function injectCursor(page) {
  await page.evaluate(() => {
    if (document.getElementById('demo-cursor')) return;
    const c = document.createElement('div');
    c.id = 'demo-cursor';
    c.innerHTML = '<svg width="26" height="26" viewBox="0 0 24 24"><path d="M5 3L19 12L12 13L9 20L5 3Z" fill="white" stroke="black" stroke-width="1.5" stroke-linejoin="round"/></svg>';
    c.style.cssText = 'position:fixed;z-index:999999;pointer-events:none;left:640px;top:360px;filter:drop-shadow(1px 1px 2px rgba(0,0,0,.35));';
    document.body.appendChild(c);
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; });
  });
}

async function injectSubtitleBar(page) {
  await page.evaluate(() => {
    if (document.getElementById('demo-subtitle')) return;
    const b = document.createElement('div');
    b.id = 'demo-subtitle';
    b.style.cssText = 'position:fixed;bottom:0;left:0;right:0;z-index:999998;text-align:center;padding:14px 24px;background:rgba(0,0,0,.78);color:#fff;font:600 19px -apple-system,"Segoe UI",sans-serif;opacity:0;transition:opacity .3s;pointer-events:none;';
    document.body.appendChild(b);
  });
}

async function showSubtitle(page, text) {
  await page.evaluate(t => { const b = document.getElementById('demo-subtitle'); b.textContent = t || ''; b.style.opacity = t ? '1' : '0'; }, text);
  if (text) await page.waitForTimeout(800);
}

async function ensureVisible(page, sel, label) {
  const ok = await page.locator(sel).first().isVisible().catch(() => false);
  console.log((ok ? 'REHEARSAL OK: ' : 'REHEARSAL FAIL: ') + label + ' (' + sel + ')');
  return ok;
}

async function moveAndClick(page, sel, label, delay = 900) {
  const el = page.locator(sel).first();
  if (!await el.isVisible().catch(() => false)) throw new Error('not visible: ' + label);
  const box = await el.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 18 });
  await page.waitForTimeout(400);
  await el.click();
  await page.waitForTimeout(delay);
}

async function typeSlowly(page, sel, text, label) {
  await moveAndClick(page, sel, label, 300);
  await page.locator(sel).first().pressSequentially(text, { delay: 45 });
  await page.waitForTimeout(500);
}

async function show(page, n) {
  await page.evaluate(i => window.show(i), n);
  await page.waitForTimeout(300);
}

/** Each step: what to do on screen. `still` is called before the PNG of that step is taken. */
const STEPS = [
  { n: 0, sub: 'Auto-close deal activities: what it does, in 6 steps', hold: 5000, check: [] },
  { n: 1, sub: 'Step 1 - Download the zip from the GitHub release', hold: 2000, check: ['#ring1'],
    act: async p => { await moveAndClick(p, '#ring1', 'zip link', 1500); } },
  { n: 2, sub: 'Step 2 - Upload it as a custom app in the developer portal', check: ['#browse', '#submit2'],
    act: async p => { await moveAndClick(p, '#browse', 'browse'); await moveAndClick(p, '#submit2', 'upload', 1500); } },
  { n: 3, sub: 'Step 3 - Install: your domain + an admin API key', check: ['#domain', '#apikey', '#install'],
    act: async p => {
      await typeSlowly(p, '#domain', 'yourcompany.myfreshworks.com', 'domain');
      await typeSlowly(p, '#apikey', 'xxxxxxxxxxxxxxxxxxxx', 'api key (masked dummy)');
      await moveAndClick(p, '#install', 'install', 1500);
    } },
  { n: 4, sub: 'Step 4 - For each custom activity type, allow "Mark as completed"', check: ['#sw1', '#sw2', '#save4'],
    act: async p => {
      await moveAndClick(p, '#sw1', 'mark as completed');
      await showSubtitle(p, 'Step 4 - ...and "Completed date", for the exact close time');
      await moveAndClick(p, '#sw2', 'completed date');
      await moveAndClick(p, '#save4', 'save', 1500);
    } },
  { n: 5, sub: 'Step 5 - Mark the deal Won (or Lost) as usual', check: ['#wonbtn'],
    act: async p => {
      await moveAndClick(p, '#wonbtn', 'won button', 1200);
      await showSubtitle(p, 'Step 5 - Closed date is optional: empty means "now"');
      await moveAndClick(p, '#confirm', 'confirm won', 1500);
    },
    still: async p => { await p.evaluate(() => document.getElementById('wonbtn').click()); } },
  { n: 6, sub: 'Step 6 - Seconds later: everything open is completed', hold: 3500, check: ['#acts6'],
    act: async p => { await p.evaluate(() => window.completeAll()); await p.waitForTimeout(4000); await showSubtitle(p, 'Step 6 - ...and a note on the deal says what was closed'); },
    still: async p => { await p.evaluate(() => window.completeAll()); await p.waitForTimeout(3800); } },
  { n: 7, sub: 'If something stays open: the note tells you why', hold: 7000, check: [] }
];

(async () => {
  const browser = await chromium.launch();

  if (REHEARSAL) {
    const page = await browser.newPage({ viewport: VIEW });
    await page.goto(URL);
    let ok = true;
    for (const s of STEPS) { await show(page, s.n); for (const c of s.check) ok = (await ensureVisible(page, c, 'step ' + s.n)) && ok; }
    await browser.close();
    console.log(ok ? 'REHEARSAL PASSED' : 'REHEARSAL FAILED');
    process.exit(ok ? 0 : 1);
  }

  // Stills: one fresh page per step, final state, 2x for sharp images.
  fs.mkdirSync(path.join(OUT, 'steps'), { recursive: true });
  for (const s of STEPS) {
    const page = await browser.newPage({ viewport: VIEW, deviceScaleFactor: 2 });
    await page.goto(URL);
    await show(page, s.n);
    if (s.n === 2) await page.evaluate(() => { document.getElementById('browse').click(); document.getElementById('submit2').click(); });
    if (s.n === 3) await page.evaluate(() => { document.getElementById('domain').value = 'yourcompany.myfreshworks.com'; document.getElementById('apikey').value = 'xxxxxxxxxxxxxxxxxxxx'; });
    if (s.n === 4) await page.evaluate(() => { ['sw1', 'sw2'].forEach(id => document.getElementById(id).classList.add('on')); });
    if (s.still) await s.still(page);
    await page.waitForTimeout(500); // let toggle/toast transitions finish
    await page.screenshot({ path: path.join(OUT, 'steps', String(s.n).padStart(2, '0') + '.png') });
    await page.close();
  }

  // Video.
  const context = await browser.newContext({ viewport: VIEW, recordVideo: { dir: OUT, size: VIEW } });
  const page = await context.newPage();
  await page.goto(URL);
  await injectCursor(page);
  await injectSubtitleBar(page);
  for (const s of STEPS) {
    await show(page, s.n);
    await showSubtitle(page, s.sub);
    await page.waitForTimeout(1600);
    if (s.act) await s.act(page);
    await page.waitForTimeout(s.hold || 1800);
  }
  await showSubtitle(page, '');
  await page.waitForTimeout(500);
  const video = page.video();
  await context.close();
  fs.copyFileSync(await video.path(), path.join(OUT, 'howto.webm'));
  console.log('saved', path.join(OUT, 'howto.webm'));
  await browser.close();
})().catch(e => { console.error('DEMO ERROR:', e.message); process.exit(1); });
