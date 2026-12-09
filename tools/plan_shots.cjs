// Top-down views of each floor with everything above cut away (furniture check).
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: { width: 1300, height: 900 } });
  const errs = []; pg.on('pageerror', (e) => errs.push(e.message)); pg.on('console', (m) => { if (m.type() === 'error' || /missing material/.test(m.text())) errs.push(m.text()); });
  await pg.goto('http://localhost:8080/', { timeout: 180000 });
  await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 180000 });
  await pg.evaluate(() => { app.setHQ(false); document.querySelector('#ui').style.display = 'none'; app.setInteriorLights(true); });
  for (const L of (process.argv[2] || '0,1,2').split(',').map(Number)) {
    await pg.evaluate((L) => {
      const lv = app.S.model.userData.levels;
      app.S.model.traverse((o) => { if (o.isMesh) { const l = o.userData.level, ly = o.userData.layer; o.visible = !(ly === 'ceilings' || ly === 'roof' || (typeof l === 'number' && l > L) || (ly === 'site')); } });
      const c = app.camera, m = app.S.model;
      const ctr = m.localToWorld(new app.THREE.Vector3(11, lv[L], 16.3));
      c.fov = 50; c.position.copy(ctr).add(new app.THREE.Vector3(0, 40, 0.01)); c.up.set(1, 0, 0); c.lookAt(ctr); c.updateProjectionMatrix();
      app.controls.enabled = false; app.controls.update = () => {};
    }, L);
    await pg.waitForTimeout(1500);
    await pg.screenshot({ path: `/tmp/tour/plan_L${L}.png` });
  }
  console.log('errors', errs.slice(0, 8));
  await b.close();
})();
