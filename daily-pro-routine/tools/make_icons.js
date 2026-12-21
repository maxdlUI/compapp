// Draws the Repline app icon (gold set dial on a dark glass tile, logo A of Dec 2026) in every size
// the web app and Windows need.   node tools/make_icons.js [outdir]   (default: icons)
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const OUT = path.resolve(process.argv[2] || path.join(__dirname, "..", "icons"));
const mark = (rx, pad) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${-pad} ${-pad} ${100 + 2 * pad} ${100 + 2 * pad}">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffdf7b"/><stop offset=".5" stop-color="#ffc33b"/><stop offset="1" stop-color="#e8a51a"/></linearGradient>
<linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#232a3b"/><stop offset="1" stop-color="#0a0c12"/></linearGradient>
<linearGradient id="r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff55"/><stop offset=".4" stop-color="#ffffff10"/><stop offset="1" stop-color="#ffffff08"/></linearGradient></defs>
<rect x="${-pad}" y="${-pad}" width="${100 + 2 * pad}" height="${100 + 2 * pad}" rx="${rx}" fill="url(#t)"/>
${rx ? `<rect x="${-pad + 1}" y="${-pad + 1}" width="${98 + 2 * pad}" height="${98 + 2 * pad}" rx="${rx - 1}" fill="none" stroke="url(#r)" stroke-width="2"/>` : ""}
<circle cx="50" cy="50" r="29" fill="none" stroke="#ffffff22" stroke-width="10" stroke-dasharray="31.6 4.84" transform="rotate(-87 50 50)"/>
<circle cx="50" cy="50" r="29" fill="none" stroke="url(#g)" stroke-width="10" stroke-dasharray="31.6 4.84 31.6 4.84 31.6 200" transform="rotate(-87 50 50)"/>
<circle cx="50" cy="50" r="6" fill="url(#g)"/></svg>`;
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage();
  const shot = async (svg, size, file) => {
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<html><body style="margin:0;background:transparent">${svg.replace("<svg ", `<svg width="${size}" height="${size}" `)}</body></html>`);
    await p.screenshot({ path: path.join(OUT, file), omitBackground: true });
  };
  await shot(mark(23, 0), 1024, "icon-1024.png");
  await shot(mark(23, 0), 512, "icon-512.png");
  await shot(mark(23, 0), 192, "icon-192.png");
  await shot(mark(0, 22), 512, "icon-maskable-512.png");   // safe zone: the dial stays inside the inner 80 %
  await shot(mark(0, 6), 180, "apple-touch-icon.png");     // iOS rounds the corners itself
  await shot(mark(23, -6), 32, "favicon-32.png");          // a little bigger ring for 32 px
  await shot(mark(23, 0), 256, "icon-window-256.png");
  for (const s of [16, 24, 32, 48, 64, 128]) await shot(mark(23, s <= 32 ? -6 : 0), s, `ico-${s}.png`);
  await b.close();
  console.log("icons written to", OUT);
})();
