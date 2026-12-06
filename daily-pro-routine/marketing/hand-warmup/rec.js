const { chromium } = require('playwright');
const [,, dir, mode] = process.argv;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('file://' + dir + '/video.html'); await p.evaluate(() => window.ready);
  const times = mode === 'test' ? [0.3, 2.5, 4.2, 8, 11.5, 15, 18] : Array.from({ length: Math.round(18.8 * 30) }, (_, i) => i / 30);
  const fs = require('fs'); fs.mkdirSync(dir + '/f', { recursive: true });
  for (let i = 0; i < times.length; i++) {
    await p.evaluate(t => window.setT(t), times[i]);
    await p.screenshot({ path: mode === 'test' ? `${dir}/test_${times[i]}.png` : `${dir}/f/${String(i).padStart(4, '0')}.jpg`, type: mode === 'test' ? 'png' : 'jpeg', quality: mode === 'test' ? undefined : 93 });
  }
  await b.close();
})();
