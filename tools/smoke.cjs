const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: 1280, height: 800 } });
  const errs = [];
  pg.on('console', (m) => { if (['error', 'warning'].includes(m.type())) errs.push(m.type() + ': ' + m.text()); });
  pg.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
  await pg.goto('http://localhost:8080/', { waitUntil: 'load' });
  await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 60000 });
  await pg.waitForTimeout(2500);
  await pg.screenshot({ path: '/tmp/shot-orbit.png' });
  console.log(await pg.evaluate(() => ({ size: app.S.size.toArray().map(v => +v.toFixed(2)), tris: app.S.tris, layers: [...app.S.layers.keys()] })));
  console.log(errs.slice(0, 20).join('\n'));
  await b.close();
})();
