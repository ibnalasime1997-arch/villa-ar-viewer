// Eye-level screenshot of each room (from the corner near its door) for checking furnishing.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: { width: 640, height: 400 } });
  const errs = []; pg.on('pageerror', (e) => errs.push(e.message));
  await pg.goto('http://localhost:8080/', { timeout: 180000 });
  await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 180000 });
  await pg.evaluate(() => { app.setHQ(false); document.querySelector('#ui').style.display = 'none'; });
  const spec = await (await fetch('http://localhost:8080/models/villa-spec.json')).json();
  const want = process.argv[2] ? process.argv[2].split(',').map(Number) : spec.rooms.map((_, i) => i);
  for (const k of want) {
    const r = spec.rooms[k];
    await pg.evaluate((r) => { app.goViewpoint({ pos: new app.THREE.Vector3(...r.pos), look: new app.THREE.Vector3(...r.look) }); app.camera.fov = 70; app.camera.updateProjectionMatrix(); }, r);
    await pg.waitForTimeout(700);
    await pg.screenshot({ path: `/tmp/tour/room_${String(k).padStart(2, '0')}_${r.kind}.jpg`, quality: 80 });
  }
  console.log('errors', errs.slice(0, 5));
  await b.close();
})();
