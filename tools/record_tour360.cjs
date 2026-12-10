// Records the guided tour as a 360° (equirectangular) video, one file per floor chapter.
//   node tools/record_tour360.cjs --chapters                 -> prints chapter times
//   node tools/record_tour360.cjs out.mp4 --from A --to B [--fps 15] [--w 3072 --face 1024]
// Each frame: a cube map around the eye (1.5 m) unwrapped to an equirect centred on the walking direction.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const FPS = +arg('--fps', 15), W = +arg('--w', 3072), FACE = +arg('--face', 1024);
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  pg.on('pageerror', (e) => console.error('pageerror', e.message));
  await pg.goto('http://localhost:' + (process.env.PORT || 8080) + '/?lang=ar', { timeout: 180000 });
  await pg.waitForFunction(() => window.app?.tour?.ready, null, { timeout: 180000 });
  await pg.evaluate(() => { document.querySelector('#ui').style.display = 'none'; app.renderer.setAnimationLoop(null); });
  if (process.argv.includes('--chapters')) {
    const r = await pg.evaluate(() => {
      const T = app.tour, out = []; let lv = 0; T.reset();
      for (let t = 0; t <= T.duration; t += 0.25) {
        T.pose(t, 0.25); const y = app.S.model.worldToLocal(app.camera.position.clone()).y;
        const l = y > 7.7 ? 2 : y > 3.9 ? 1 : 0; if (l > lv) { out.push(t); lv = l; }
      }
      return { dur: T.duration, cuts: out };
    });
    console.log(JSON.stringify(r)); await b.close(); return;
  }
  const OUT = process.argv[2], FROM = +arg('--from', 0);
  const end = +arg('--to', await pg.evaluate(() => app.tour.duration));
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-maxrate', '3500k', '-bufsize', '7000k', '-pix_fmt', 'yuv420p', ...(OUT.endsWith('.ts') ? ['-f', 'mpegts'] : ['-movflags', '+faststart']), OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round((end - FROM) * FPS) - 1; const t0 = Date.now();
  await pg.evaluate(([from, fps]) => {
    app.setMode('tour'); app.tour.playing = false; app.tour.reset();
    for (let i = 0; i < Math.round(from * fps); i++) app.tour.pose(i / fps, 1 / fps);
    app.renderer.shadowMap.autoUpdate = false; app.renderer.shadowMap.needsUpdate = true;
  }, [FROM, FPS]);
  for (let i = 0; i <= n; i++) {
    const url = await pg.evaluate(([t, dt, w, f]) => app.tourFrame360(t, dt, w, f), [FROM + i / FPS, 1 / FPS, W, FACE]);
    if (!ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'))) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 60 === 0) console.log(`frame ${i}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  await b.close();
  console.log('wrote', OUT);
})();
