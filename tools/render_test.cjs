// Renders a photoreal (path traced) image from a viewpoint, for checking.
//   node tools/render_test.cjs out.png [viewpoint] [samples] [w h]
const { chromium } = require('playwright');
const fs = require('fs');
const [OUT = '/tmp/render.png', VP = 'hall', N = '64', W = '800', H = '500'] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: +W, height: +H } });
  const errs = []; pg.on('pageerror', (e) => errs.push(e.message)); pg.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await pg.goto('http://localhost:8080/', { timeout: 180000 });
  await pg.waitForFunction(() => window.app?.S?.model && window.app.tour?.ready, null, { timeout: 180000 });
  if (VP !== 'orbit') { await pg.evaluate((id) => app.goViewpoint(app.S.viewpoints.find((v) => v.id === id)), VP); await pg.waitForTimeout(800); }
  await pg.evaluate(() => { app.renderer.setAnimationLoop(null); });
  if (process.env.PRE) await pg.evaluate(process.env.PRE);
  const t0 = Date.now();
  await pg.evaluate(() => app.startRender());
  console.log('scene ready', (Date.now() - t0) / 1000, 's');
  const url = await pg.evaluate(async (n) => {
    const t0 = performance.now();
    while (app.photo.samples < n && performance.now() - t0 < (window.__cap || 480000)) { app.photo.step(); await new Promise((r) => setTimeout(r, 0)); }
    app.photo.step();
    return [app.photo.samples, app.renderer.domElement.toDataURL('image/png')];
  }, +N);
  console.log('samples', url[0], (Date.now() - t0) / 1000, 's', errs.slice(0, 5));
  fs.writeFileSync(OUT, Buffer.from(url[1].split(',')[1], 'base64'));
  await b.close();
})();
