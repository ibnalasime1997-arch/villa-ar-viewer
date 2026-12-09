// Records the guided tour to an MP4 by rendering every frame in the page
// (frame-exact, independent of headless GPU speed) and piping JPEGs to ffmpeg.
//   node tools/record_tour.cjs out.mp4 [--fps 24] [--w 1280 --h 720] [--preview 12] [--hq]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const OUT = process.argv[2] || '/tmp/tour.mp4';
const FPS = +arg('--fps', 24), W = +arg('--w', 1280), H = +arg('--h', 720), PREVIEW = +arg('--preview', 0);
const FROM = +arg('--from', 0), TO = arg('--to', null);
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  pg.on('pageerror', (e) => console.error('pageerror', e.message));
  await pg.goto('http://localhost:8080/?lang=ar', { timeout: 180000 });
  await pg.waitForFunction(() => window.app?.tour?.ready, null, { timeout: 180000 });
  await pg.evaluate((hq) => { app.setHQ(hq); document.querySelector('#ui').style.display = 'none'; app.renderer.setAnimationLoop(null); }, process.argv.includes('--hq'));
  const dur = await pg.evaluate(() => app.tour.duration);
  console.log('duration', dur.toFixed(1), 's');
  const end = TO ? +TO : dur;
  if (process.argv.includes('--audit')) {
    const r = await pg.evaluate((dur) => {
      const tr = app.tour, out = []; tr.reset();
      for (let t = 0; t <= dur; t += 1 / 8) {
        tr.pose(t, 1 / 8);
        const o = app.camera.position.clone(); const yaw = tr.yaw;
        out.push([t, tr._depth(o, yaw)]);
      }
      return out;
    }, dur);
    const bad = r.filter(([, d]) => d < 1.2);
    console.log(`blocked view (<1.2 m) ${(100 * bad.length / r.length).toFixed(1)}% of time`);
    let run = null; const runs = [];
    for (const [t] of bad) { if (run && t - run[1] <= 0.26) run[1] = t; else { run = [t, t]; runs.push(run); } }
    console.log(runs.filter((x) => x[1] - x[0] >= 0.5).map((x) => `${x[0].toFixed(1)}-${x[1].toFixed(1)}`).join('  '));
    await b.close(); return;
  }
  if (PREVIEW) {
    fs.mkdirSync(OUT, { recursive: true });
    await pg.evaluate(() => app.tourFrame(0, 1));
    for (let i = 0; i < PREVIEW; i++) {
      const t = FROM + (end - FROM) * i / (PREVIEW - 1);
      // warm the turn smoothing for 2 s before the sample
      await pg.evaluate((t) => { app.tour.yaw = null; for (let k = 40; k > 0; k--) app.tour.pose(Math.max(0, t - k / 20), 1 / 20); }, t);
      const url = await pg.evaluate((t) => app.tourFrame(t, 1 / 20), t);
      fs.writeFileSync(`${OUT}/f${String(i).padStart(2, '0')}_${t.toFixed(0)}s.jpg`, Buffer.from(url.split(',')[1], 'base64'));
    }
    await b.close(); return;
  }
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  const n = Math.round((end - FROM) * FPS) - 1; const t0 = Date.now();
  // replay the gaze smoothing up to the chunk start so chunks join seamlessly
  await pg.evaluate(([from, fps]) => { app.setMode('tour'); app.tour.playing = false; app.tour.reset(); for (let i = 0; i < Math.round(from * fps); i++) app.tour.pose(i / fps, 1 / fps); }, [FROM, FPS]);
  for (let i = 0; i <= n; i++) {
    const url = await pg.evaluate(([t, dt]) => app.tourFrame(t, dt), [FROM + i / FPS, 1 / FPS]);
    if (!ff.stdin.write(Buffer.from(url.split(',')[1], 'base64'))) await new Promise((r) => ff.stdin.once('drain', r));
    if (i % 120 === 0) console.log(`frame ${i}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  await b.close();
  console.log('wrote', OUT);
})();
