// Usage: node frames.js snap 1.5 4.6 ...   -> snaps/t_<t>.png
//        node frames.js all                -> frames/f_00000.jpg ... (30 fps)
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const path = require('path'), fs = require('fs');
(async () => {
  const dir = path.resolve(__dirname, '..');
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + dir + '/index.html'); await p.evaluate(() => document.fonts.ready);
  const mode = process.argv[2];
  if (mode === 'snap') {
    fs.mkdirSync(dir + '/snaps', { recursive: true });
    for (const t of process.argv.slice(3)) { await p.evaluate(t => render(+t), t); await p.screenshot({ path: `${dir}/snaps/t_${t}.png` }); }
  } else {
    fs.mkdirSync(dir + '/frames', { recursive: true });
    const dur = await p.evaluate(() => DURATION), n = Math.round(dur * 30);
    for (let i = 0; i < n; i++) { await p.evaluate(t => render(t), i / 30);
      await p.screenshot({ path: `${dir}/frames/f_${String(i).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 92 }); }
  }
  console.log(errs.length ? 'ERRORS: ' + errs.join(' | ') : 'ok'); await b.close();
})();
