// End-to-end functional tests in headless Chrome (SwiftShader WebGL).
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2] || '/tmp/arv-test';
fs.mkdirSync(OUT, { recursive: true });
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  ${info}`); };
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, locale: 'ar-SA' });
  const pg = await ctx.newPage();
  const errs = [];
  pg.on('pageerror', (e) => errs.push(e.message));
  pg.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errs.push(m.text()); });
  await pg.goto('http://localhost:8080/', { waitUntil: 'load', timeout: 180000 });
  await pg.waitForFunction(() => window.app?.S?.model, null, { timeout: 180000 });
  await pg.waitForTimeout(1500);

  // 1 load
  const info = await pg.evaluate(() => ({ size: app.S.size.toArray(), layers: [...app.S.layers.keys()], tris: app.S.tris, dir: document.documentElement.dir }));
  check('Villa model loads from plans', info.layers.length >= 10 && info.tris > 5000, `layers=${info.layers.length} tris=${info.tris}`);
  check('Real-world size (plot 22 x 32.56 m, height ~12 m)', info.size[0] > 21 && info.size[0] < 36 && info.size[2] > 32 && info.size[2] < 48 && info.size[1] > 11 && info.size[1] < 13, info.size.map((v) => v.toFixed(2)).join(' x '));
  check('Arabic UI by default, RTL', info.dir === 'rtl');
  await pg.screenshot({ path: `${OUT}/01-orbit-ar.png` });
  await pg.evaluate(() => app.setHQ(false));   // keep the software GPU fast for the remaining steps

  // 2 layer toggle
  await pg.click('input[data-layer="walls_ext"]');
  const hidden = await pg.evaluate(() => app.S.layers.get('walls_ext').meshes.every((m) => !m.visible));
  check('Hide exterior walls layer', hidden);
  await pg.click('input[data-layer="roof"]');
  await pg.screenshot({ path: `${OUT}/02-layers-off.png` });
  await pg.click('#layersAll');
  check('Show all layers', await pg.evaluate(() => [...app.S.layers.values()].every((L) => L.meshes.every((m) => m.visible))));

  // 3 levels
  await pg.locator('#levelChips .mini').nth(1).click();
  const lv = await pg.evaluate(() => { const ms = []; app.content.traverse((o) => o.isMesh && ms.push(o)); return { up: ms.filter((m) => m.userData.level >= 1).every((m) => !m.visible), gf: ms.filter((m) => m.userData.level === 0).every((m) => m.visible) }; });
  check('Show ground floor only', lv.up && lv.gf);
  await pg.screenshot({ path: `${OUT}/03-ground-floor.png` });
  await pg.locator('#levelChips .mini').nth(0).click();

  // 4 section
  await pg.click('.tabs button[data-tab="section"]');
  await pg.locator('#cutChips .mini').nth(2).click();
  const clip = await pg.evaluate(() => ({ n: app.renderer.clippingPlanes.length, c: app.renderer.clippingPlanes[0]?.constant }));
  check('Horizontal section at first-floor plan', clip.n === 1 && clip.c > 5 && clip.c < 6.5, `cut y=${clip.c?.toFixed(2)}`);
  await pg.screenshot({ path: `${OUT}/04-section-ff.png` });
  await pg.locator('#cutChips .mini').nth(0).click();
  check('Remove section', await pg.evaluate(() => app.renderer.clippingPlanes.length === 0));

  // 5 sun
  await pg.click('.tabs button[data-tab="light"]');
  const s1 = await pg.evaluate(() => app.scene.children.find((o) => o.isDirectionalLight).position.toArray());
  await pg.fill('#timeRange', '8');
  await pg.dispatchEvent('#timeRange', 'input');
  const s2 = await pg.evaluate(() => app.scene.children.find((o) => o.isDirectionalLight).position.toArray());
  check('Sun moves with time of day', Math.hypot(s1[0] - s2[0], s1[2] - s2[2]) > 1);
  const east = await pg.evaluate(() => { const d = app.sunDirection(8, 90); return d.toArray(); });
  check('Morning sun comes from the east (plan east = -Z)', east[2] < -0.3, east.map((v) => v.toFixed(2)).join(','));
  await pg.screenshot({ path: `${OUT}/05-morning-sun.png` });

  // 6 walk
  await pg.evaluate(() => app.goViewpoint(app.S.viewpoints.find((v) => v.id === 'hall')));
  await pg.waitForTimeout(800);
  const w0 = await pg.evaluate(() => ({ mode: app.S.mode, feet: app.walk.feet.toArray() }));
  check('Walk mode starts at family hall on ground floor level', w0.mode === 'walk' && Math.abs(w0.feet[1] - 0.45) < 0.08, `feet y=${w0.feet[1].toFixed(2)}`);
  await pg.screenshot({ path: `${OUT}/06-walk-hall.png` });
  await pg.keyboard.down('KeyW'); await pg.waitForTimeout(300);
  const keyOk = await pg.evaluate(() => app.walk.keys.has('KeyW'));
  await pg.evaluate(() => { for (let i = 0; i < 30; i++) app.walk.update(0.033); });   // fixed timestep (headless GPU is slow)
  await pg.keyboard.up('KeyW');
  const w1 = await pg.evaluate(() => app.walk.feet.toArray());
  check('Keyboard reaches the walker', keyOk);
  const moved = Math.hypot(w1[0] - w0.feet[0], w1[2] - w0.feet[2]);
  check('Walk forward with keyboard', moved > 0.5, `moved ${moved.toFixed(2)} m`);
  // collision: push against a wall for 8 s; must stay inside the plot
  await pg.evaluate(() => { app.walk.keys.add('KeyW'); for (let i = 0; i < 400; i++) app.walk.update(0.033); app.walk.keys.clear(); });
  const w2 = await pg.evaluate(() => { const p = app.walk.feet.clone(); const l = app.S.model.worldToLocal(p.clone()); return { w: p.toArray(), l: l.toArray() }; });
  check('Walls stop the walker (collision)', w2.l[0] > 0 && w2.l[0] < 22 && w2.l[2] > 0 && w2.l[2] < 32.6, `local x=${w2.l[0].toFixed(2)} z=${w2.l[2].toFixed(2)}`);
  // guided tour (eye level 1.5 m: ground -> first -> annex) + video icon
  check('Video tour icon is shown', await pg.isVisible('#btnTour'));
  await pg.click('#btnTour'); await pg.waitForTimeout(800);
  const p360 = await pg.evaluate(() => ({ open: !document.querySelector('#pano360').hidden, src: app.pano.video.getAttribute('src') || '', chaps: document.querySelectorAll('#panoChapters .chip').length }));
  check('Tour icon opens the 360° video player with floor chapters', p360.open && /media\/tour360-1\.mp4$/.test(p360.src) && p360.chaps === 3, JSON.stringify(p360));
  const box = await pg.locator('#pano360 canvas').boundingBox();
  const py0 = await pg.evaluate(() => app.pano.yaw);
  await pg.mouse.move(box.x + box.width / 2, box.y + box.height / 2); await pg.mouse.down(); await pg.mouse.move(box.x + box.width / 2 + 200, box.y + box.height / 2, { steps: 5 }); await pg.mouse.up();
  check('Dragging the 360° video turns the view', Math.abs((await pg.evaluate(() => app.pano.yaw)) - py0) > 0.3);
  await pg.evaluate(() => document.querySelector('#panoFlat').click()); await pg.waitForTimeout(300);
  check('Flat video is still available from the 360° player', await pg.evaluate(() => /media\/tour\.mp4$/.test(document.querySelector('#modalBody video')?.src || '') && document.querySelector('#pano360').hidden));
  await pg.click('#modalBody button'); await pg.waitForTimeout(300);
  const look = await pg.evaluate(() => { app.tour.playing = false; app.tour.pose(20, 1 / 8); const q0 = app.camera.quaternion.clone(); app.tour.look(1.2, 0); const d = q0.angleTo(app.camera.quaternion); app.tour.look(-1.2, 0); return d; });
  check('Live tour: drag looks around while walking', look > 1.1, `turned ${look.toFixed(2)} rad`);
  const tr = await pg.evaluate(() => {
    const T = app.tour, eyeAt = (t) => { T.pose(t, 1 / 8); return app.S.model.worldToLocal(app.camera.position.clone()).y; };
    T.playing = false;
    const ys = []; for (let t = 0; t <= T.duration; t += T.duration / 400) ys.push(eyeAt(t));
    return { mode: app.S.mode, start: ys[0], end: ys[ys.length - 1], lv1: ys.some((y) => Math.abs(y - 5.79) < 0.02), dur: T.duration };
  });
  check('Tour plays in 3D from the entrance at eye height 1.5 m', tr.mode === 'tour' && Math.abs(tr.start - 1.95) < 0.02, `eye ${tr.start.toFixed(2)}`);
  check('Tour climbs to the first floor and ends in the annex', tr.lv1 && Math.abs(tr.end - 9.63) < 0.02, `end eye ${tr.end.toFixed(2)}, ${tr.dur.toFixed(0)} s`);
  await pg.click('#tourStop'); await pg.waitForTimeout(300);
  check('Closing the tour returns to 3D view', await pg.evaluate(() => app.S.mode === 'orbit'));
  // furnishing from the plans + photoreal render button
  const fur = await pg.evaluate(async () => { const sp = await (await fetch('models/villa-spec.json')).json(); const c = {}; for (const it of sp.items) c[it.t] = (c[it.t] || 0) + 1; return { n: sp.items.length, c, rooms: sp.rooms.length }; });
  check('Rooms furnished from the plans (kitchen, bathrooms, beds, sofas)', fur.n > 150 && fur.c.kbase >= 3 && fur.c.toilet >= 10 && fur.c.vanity >= 10 && fur.c.bed >= 8 && fur.c.sofa >= 6, `${fur.n} items, ${fur.rooms} rooms`);
  check('Render button is shown', await pg.isVisible('#btnRender'));
  await pg.evaluate(() => app.goViewpoint(app.S.viewpoints.find((v) => v.id === 'hall'))); await pg.waitForTimeout(300);
  await pg.click('#btnRender');
  const rs = await pg.evaluate(async () => {
    const t0 = performance.now();
    while (!(app.photo.active && app.photo.samples >= 1) && performance.now() - t0 < 120000) await new Promise((r) => setTimeout(r, 200));
    return { active: app.photo.active, samples: app.photo.samples, ui: !document.querySelector('#renderUI').hidden, interior: app.photo.interior };
  });
  check('Render accumulates path-traced samples of the current view', rs.active && rs.samples >= 1 && rs.ui && rs.interior, JSON.stringify(rs));
  await pg.evaluate(() => document.querySelector('#renderClose').click()); await pg.waitForTimeout(300);   // (the page is busy path tracing in software GL)
  check('Closing the render restores the live view', await pg.evaluate(() => !app.photo.active && document.querySelector('#renderUI').hidden && app.scene.environment !== null));
  await pg.evaluate(() => app.goViewpoint(app.S.viewpoints.find((v) => v.id === 'hall'))); await pg.waitForTimeout(300);
  await pg.screenshot({ path: `${OUT}/07-walk-wall.png` });
  // first floor viewpoint: gravity keeps you on the slab at +4.29
  await pg.evaluate(() => app.goViewpoint(app.S.viewpoints.find((v) => v.id === 'first')));
  await pg.waitForTimeout(1200);
  const f1 = await pg.evaluate(() => app.walk.feet.y);
  check('First floor viewpoint stands on the +4.29 slab', Math.abs(f1 - 4.29) < 0.1, `y=${f1.toFixed(2)}`);
  await pg.screenshot({ path: `${OUT}/08-walk-first.png` });
  // stairs: start in the hall at the foot of the GF stair and walk up flight 1
  const st = await pg.evaluate(() => {
    const T = app.THREE; const m = app.S.model; const w = app.walk;
    w.start(m.localToWorld(new T.Vector3(11.5, 0.45, 9.0)), m.localToWorld(new T.Vector3(11.5, 2.0, 2.0)));
    w.keys.add('KeyW'); for (let i = 0; i < 120; i++) w.update(0.033); w.keys.clear();
    return w.feet.y;
  });
  await pg.waitForTimeout(500);
  check('Climb the stairs (gravity + steps)', st > 1.8, `y after climbing=${st.toFixed(2)}`);
  await pg.screenshot({ path: `${OUT}/09-stairs.png` });
  await pg.evaluate(() => app.setMode('orbit'));

  // 7 AR on desktop -> QR fallback
  await pg.click('.dock button[data-mode="ar"]');
  await pg.waitForTimeout(500);
  const qr = await pg.evaluate(() => !document.querySelector('#modal').hidden && !!document.querySelector('#modal img'));
  check('AR on desktop shows QR code to open on phone', qr);
  await pg.screenshot({ path: `${OUT}/10-ar-desktop-qr.png` });
  await pg.click('#modalClose');

  // 8 exports: GLB + USDZ of the villa (also deliverables)
  const exp = await pg.evaluate(async () => {
    const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
    const { exportVisibleUSDZ } = await import('/js/quicklook.js');
    const glb = await new GLTFExporter().parseAsync(app.S.model, { binary: true });
    const usdz = await exportVisibleUSDZ(app.content, 1);
    const b64 = (buf) => { let s = ''; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode(...u.subarray(i, i + 0x8000)); return btoa(s); };
    return { glb: b64(glb), usdz: b64(await usdz.arrayBuffer()) };
  });
  fs.writeFileSync(`${OUT}/villa.glb`, Buffer.from(exp.glb, 'base64'));
  fs.writeFileSync(`${OUT}/villa.usdz`, Buffer.from(exp.usdz, 'base64'));
  check('Export villa to GLB', fs.statSync(`${OUT}/villa.glb`).size > 100000, `${(fs.statSync(`${OUT}/villa.glb`).size / 1e6).toFixed(1)} MB`);
  check('Export villa to USDZ (iPhone AR Quick Look)', fs.statSync(`${OUT}/villa.usdz`).size > 100000, `${(fs.statSync(`${OUT}/villa.usdz`).size / 1e6).toFixed(1)} MB`);

  // 9 import GLB
  await pg.setInputFiles('#fileInput', `${OUT}/villa.glb`);
  await pg.waitForFunction(() => app.S.name === 'villa.glb', null, { timeout: 60000 });
  const imp = await pg.evaluate(() => ({ layers: [...app.S.layers.keys()], size: app.S.size.toArray() }));
  check('Import GLB file (layers kept from file)', imp.layers.includes('walls_ext') && imp.layers.includes('windows'), imp.layers.join(','));
  await pg.screenshot({ path: `${OUT}/11-imported-glb.png` });
  // 10 import USDZ
  await pg.setInputFiles('#fileInput', `${OUT}/villa.usdz`);
  await pg.waitForFunction(() => app.S.name === 'villa.usdz', null, { timeout: 60000 }).catch(() => {});
  const iu = await pg.evaluate(() => ({ name: app.S.name, tris: app.S.tris, size: app.S.size.toArray() }));
  check('Import USDZ file', iu.name === 'villa.usdz' && iu.tris > 1000, `tris=${iu.tris} size=${iu.size.map((v) => v.toFixed(1)).join('x')}`);
  await pg.screenshot({ path: `${OUT}/12-imported-usdz.png` });
  // 11 language
  await pg.click('.tabs button[data-tab="model"]');
  await pg.click('#btnSample');
  await pg.waitForFunction(() => app.S.isVilla, null, { timeout: 60000 });
  await pg.click('#btnLang');
  check('Switch to English (LTR)', await pg.evaluate(() => document.documentElement.dir === 'ltr' && document.querySelector('[data-i18n="walk"]').textContent === 'Walk inside'));
  await pg.click('#btnLang');

  // 12 gesture math
  const gm = await pg.evaluate(async () => {
    const { twoFingerDelta, scaleLabel } = await import('/js/ar.js');
    const d = twoFingerDelta({ x: 0, y: 0 }, { x: 100, y: 0 }, { x: 0, y: 0 }, { x: 0, y: 200 });
    return { rot: d.rotate, scale: d.scale, l1: scaleLabel(1), l2: scaleLabel(0.01), l3: scaleLabel(0.02) };
  });
  check('Two-finger rotate / pinch math', Math.abs(gm.rot + Math.PI / 2) < 1e-6 && Math.abs(gm.scale - 2) < 1e-6);
  check('Scale labels', gm.l1 === '1:1' && gm.l2 === '1:100' && gm.l3 === '1:50', `${gm.l1} ${gm.l2} ${gm.l3}`);

  await pg.close();
  // 13 phone layout (iPhone size) in Arabic
  const ph = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'en-US', userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36' });
  const pp = await ph.newPage();
  await pp.goto('http://localhost:8080/'); await pp.waitForFunction(() => window.app?.S?.model, null, { timeout: 180000 }); await pp.waitForTimeout(1500);
  await pp.screenshot({ path: `${OUT}/13-phone.png` });
  const tabs = await pp.evaluate(() => [...document.querySelectorAll('.tabs button, .dock button')].map((b) => b.textContent.trim()));
  check('Phone set to English still opens in Arabic (tabs)', tabs.every((x) => /[\u0600-\u06FF]/.test(x)), tabs.join(' | '));
  await pp.click('#panelGrip'); await pp.waitForTimeout(400);
  await pp.screenshot({ path: `${OUT}/14-phone-panel.png` });
  await pp.click('#panelGrip');
  await pp.click('.dock button[data-mode="walk"]'); await pp.waitForTimeout(1200);
  // arrow pad: hold forward, then turn
  const f0 = await pp.evaluate(() => app.walk.feet.toArray());
  const y0 = await pp.evaluate(() => app.walk.yaw);
  const ub = await pp.locator('#joy .up').boundingBox();
  await pp.mouse.move(ub.x + ub.width / 2, ub.y + ub.height / 2); await pp.mouse.down();
  await pp.evaluate(() => { for (let i = 0; i < 30; i++) app.walk.update(0.033); }); await pp.mouse.up();   // fixed timestep (headless GPU is slow)
  const fj = await pp.evaluate(() => app.walk.feet.toArray());
  const rb = await pp.locator('#joy .rt').boundingBox();
  await pp.mouse.move(rb.x + rb.width / 2, rb.y + rb.height / 2); await pp.mouse.down();
  await pp.evaluate(() => { for (let i = 0; i < 15; i++) app.walk.update(0.033); }); await pp.mouse.up();
  const y1 = await pp.evaluate(() => app.walk.yaw);
  const f2 = await pp.evaluate(() => app.walk.feet.toArray());
  check('Phone: turn arrow turns without moving', y1 < y0 - 0.3 && Math.hypot(f2[0] - fj[0], f2[2] - fj[2]) < 0.05, `yaw ${y0.toFixed(2)}>${y1.toFixed(2)}`);
  check('Phone: forward arrow walks', Math.hypot(fj[0] - f0[0], fj[2] - f0[2]) > 0.3, JSON.stringify([f0,fj]));
  await pp.screenshot({ path: `${OUT}/15-phone-walk.png` });
  // AR on Android without WebXR in headless -> explains requirement
  await pp.evaluate(() => app.setMode('orbit'));
  await pp.click('.dock button[data-mode="ar"]'); await pp.waitForTimeout(500);
  check('Phone without AR support gets a clear message', await pp.evaluate(() => !document.querySelector('#modal').hidden));

  await pp.close();
  // 14 AR session flow with a mocked WebXR runtime (hit-test -> place -> scale -> inside)
  const ap = await ph.newPage();
  await ap.addInitScript(() => {
    const pose = (m) => ({ transform: { matrix: new Float32Array(m) } });
    class FakeSession extends EventTarget {
      constructor() { super(); this.renderState = { baseLayer: null }; this.inputSources = []; this.enabledFeatures = ['hit-test', 'dom-overlay']; this.visibilityState = 'visible'; }
      async requestReferenceSpace() { return { getOffsetReferenceSpace() { return this; } }; }
      async requestHitTestSource() { return { cancel() {} }; }
      updateRenderState(s) { Object.assign(this.renderState, s); }
      requestAnimationFrame() { return 0; } cancelAnimationFrame() {}
      async end() { this.dispatchEvent(new Event('end')); }
    }
    window.__fake = { hit: pose([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,-1.4,-3,1]) };
    Object.defineProperty(navigator, 'xr', { configurable: true, value: { isSessionSupported: async () => true, requestSession: async () => (window.__session = new FakeSession()), addEventListener() {} } });
  });
  await ap.goto('http://localhost:8080/', { timeout: 180000 }); await ap.waitForFunction(() => window.app?.S?.model, null, { timeout: 180000 });
  const arRes = await ap.evaluate(async () => {
    const m = await import('/js/ar.js');
    // drive ARSession directly with a fake renderer.xr so no real XR device is needed
    const fakeXR = { enabled: false, setReferenceSpaceType() {}, async setSession() {}, getReferenceSpace() { return {}; }, getCamera() { return app.camera; } };
    const states = [];
    const s = new m.ARSession({ renderer: { xr: fakeXR }, scene: app.scene, camera: app.camera, placement: app.placement, onState: (x) => states.push(x), onEnd: () => states.push('end') });
    await s.start(document.querySelector('#ui'));
    s.frame({ getHitTestResults: () => [{ getPose: () => window.__fake.hit }] });
    const placed = s.place();
    const pos = app.placement.position.toArray();
    s.setScale(1 / 50);
    const sc = app.placement.scale.x;
    s.putInside(new app.THREE.Vector3(2, 0.45, 3));
    const inside = app.placement.scale.x;
    await s.end();
    return { states, placed, pos, sc, inside };
  });
  check('AR: hit-test finds floor, building placed on it', arRes.placed && Math.abs(arRes.pos[1] + 1.4) < 1e-3 && Math.abs(arRes.pos[2] + 3) < 1e-3, JSON.stringify(arRes.pos));
  check('AR: change display scale (1:50)', Math.abs(arRes.sc - 0.02) < 1e-6);
  check('AR: "put me inside" returns to 1:1', arRes.inside === 1);
  check('AR: session ends cleanly', arRes.states.includes('end'), arRes.states.join('>'));

  check('No JavaScript errors', errs.length === 0, errs.slice(0, 5).join(' | '));
  fs.writeFileSync(`${OUT}/results.json`, JSON.stringify(results, null, 2));
  console.log(`\n${results.filter((r) => r.ok).length}/${results.length} passed`);
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
