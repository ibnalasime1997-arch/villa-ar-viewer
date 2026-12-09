// Renders named camera views: node shots.cjs out.png "px,py,pz" "tx,ty,tz" [walk]
const { chromium } = require('playwright');
(async () => {
  const [out, p, t, mode] = process.argv.slice(2);
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: { width: 1280, height: 800 } });
  await pg.goto(process.env.BASE_URL || 'http://localhost:8080/'); await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 90000 });
  await pg.evaluate(([p, t, mode]) => {
    const T = app.THREE; const m = app.S.model; const P = p.split(',').map(Number), Q = t.split(',').map(Number);
    document.querySelector('#panel').style.display = 'none'; document.querySelector('#vpBar').style.display = 'none';
    if (mode === 'walk') { app.setMode('walk'); app.walk.start(m.localToWorld(new T.Vector3(...P)), m.localToWorld(new T.Vector3(...Q))); app.walk.stop(); }
    else { const a = m.localToWorld(new T.Vector3(...P)), c = m.localToWorld(new T.Vector3(...Q)); app.camera.position.copy(a); app.controls.target.copy(c); app.controls.update(); }
  }, [p, t, mode || '']);
  await pg.waitForTimeout(7000);
  await pg.screenshot({ path: out });
  await b.close();
})();
