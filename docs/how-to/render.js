const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1300, height: 800 }, deviceScaleFactor: 1 });
  await p.goto('file://' + __dirname + '/frames.html');
  for (let i = 0; i < 8; i++) await p.locator('#f' + i).screenshot({ path: `step-${i}.png` });
  await b.close();
})();
