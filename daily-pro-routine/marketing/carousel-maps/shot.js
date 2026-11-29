const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + process.argv[2] + '/slides.html'); await p.waitForTimeout(800);
  for (let i = 1; i <= 9; i++) await p.locator('#s' + i).screenshot({ path: `${process.argv[2]}/out/slide-${i}.png` });
  await b.close(); })();
