const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage();
  await pg.goto('http://localhost:8080/'); await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 60000 });
  const r = await pg.evaluate(() => {
    const T = app.THREE; const m = app.S.model; const w = app.walk;
    app.setMode('walk');
    w.start(m.localToWorld(new T.Vector3(11.5, 0.45, 9.0)), m.localToWorld(new T.Vector3(11.5, 2.0, 2.0)));
    w.keys.add('KeyW'); const log = [];
    for (let i = 0; i < 200; i++) { w.update(0.033); if (i % 10 === 0) { const l = m.worldToLocal(w.feet.clone()); log.push([l.x.toFixed(2), l.y.toFixed(2), l.z.toFixed(2)].join(',')); } }
    w.keys.clear(); return log;
  });
  console.log(r.join('\n')); await b.close();
})();
