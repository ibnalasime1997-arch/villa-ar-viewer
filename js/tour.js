// Guided eye-level tour: follows the path in models/tour.json (planned from
// the floor plans by tools/tour_plan.py) at a walking pace, slower on stairs.
import * as THREE from 'three';

const WALK = 1.2, STAIR = 0.55, LOOK = 3.0, MAX_TURN = 1.7, DWELL = 1.6; // m/s, m/s, m ahead, rad/s

export class Tour {
  constructor(camera, getColliders) {
    this.camera = camera; this.getColliders = getColliders; this.ready = false; this.t = 0; this.playing = false;
    this.ray = new THREE.Raycaster(); this.ray.firstHitOnly = true;
  }
  _depth(o, yaw) {   // how far the eye can see in a horizontal direction (m, capped)
    this.ray.set(o, new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw))); this.ray.far = 9;
    const h = this.ray.intersectObjects(this.getColliders?.() || [], false)[0];
    return h ? h.distance : 9;
  }
  /** steer the gaze toward open space near the walking direction, so the view never fills with a wall */
  _bestYaw(o, want) {
    if (!this.getColliders) return want;
    let best = want, bs = -1e9;
    for (let k = -8; k <= 8; k++) {
      const y = want + k * 0.14;
      const d = (this._depth(o, y - 0.12) + 2 * this._depth(o, y) + this._depth(o, y + 0.12)) / 4;
      const s = Math.min(d, 7) - 1.0 * Math.abs(k * 0.14);
      if (s > bs) { bs = s; best = y; }
    }
    return best;
  }

  load(data, toWorld) {
    this.eye = data.eye ?? 1.5;
    const pts = [], stair = [];
    for (const seg of data.segments) for (const p of seg.pts) {
      const w = toWorld(new THREE.Vector3(p[0], p[1], p[2]));
      if (pts.length && pts[pts.length - 1].distanceTo(w) < 0.05) continue;
      pts.push(w); stair.push(/^stair/.test(seg.label || ''));
    }
    this.curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.5);
    this.len = this.curve.getLength();
    // time table: arc length -> seconds, slower near stair points
    const N = Math.ceil(this.len / 0.05); this.N = N;
    this.T = new Float32Array(N + 1);
    const stairPts = pts.filter((_, i) => stair[i]);
    const stops = (data.stops || []).map((p) => toWorld(new THREE.Vector3(p[0], p[1], p[2])));
    const dwellAt = new Set(stops.map((s) => { let best = 0, bd = 1e9; for (let i = 0; i <= N; i++) { const d = this.curve.getPointAt(i / N).distanceTo(s); if (d < bd) { bd = d; best = i; } } return best; }));
    const tmp = new THREE.Vector3();
    for (let i = 1; i <= N; i++) {
      this.curve.getPointAt(i / N, tmp);
      const onStair = stairPts.some((s) => Math.abs(s.y - tmp.y) < 2.2 && Math.hypot(s.x - tmp.x, s.z - tmp.z) < 0.9) && Math.abs(this._slope(i / N)) > 0.12;
      let near = 1; for (const s of stops) near = Math.min(near, tmp.distanceTo(s) / 1.4);
      const ease = Math.min(1, i / 40, (N - i) / 40, 0.25 + 0.75 * near) * 0.8 + 0.2;   // slow into rooms, gentle start/stop
      // slow down through bends and doorways so the gaze can keep up
      const a = this.curve.getPointAt(Math.max(0, i / N - 1.2 / this.len)), c = this.curve.getPointAt(Math.min(1, i / N + 1.2 / this.len));
      let turn = Math.atan2(c.x - tmp.x, c.z - tmp.z) - Math.atan2(tmp.x - a.x, tmp.z - a.z); turn = Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn)));
      const bend = 1 / (1 + 0.9 * Math.max(0, turn - 0.25));
      this.T[i] = this.T[i - 1] + (this.len / N) / ((onStair ? STAIR : WALK) * ease * bend) + (dwellAt.has(i) ? DWELL : 0);
    }
    this.duration = this.T[N];
    this.ready = true;
    this.reset();
  }
  _slope(u) {
    const a = this.curve.getPointAt(Math.max(0, u - 0.002)), b = this.curve.getPointAt(Math.min(1, u + 0.002));
    return (b.y - a.y) / (Math.hypot(b.x - a.x, b.z - a.z) || 1e-3);
  }
  _u(t) {   // seconds -> curve parameter
    const T = this.T; t = Math.max(0, Math.min(this.duration, t));
    let lo = 0, hi = this.N;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (T[m] <= t) lo = m; else hi = m; }
    const f = (t - T[lo]) / ((T[hi] - T[lo]) || 1);
    return (lo + f) / this.N;
  }
  reset() { this.t = 0; this.yaw = null; this.pitch = 0; this.lookYaw = 0; this.lookPitch = 0; }
  /** free look on top of the guided gaze (drag to look around 360 deg while walking) */
  look(dYaw, dPitch) { this.lookYaw = (this.lookYaw || 0) + dYaw; this.lookPitch = Math.max(-1.2, Math.min(1.2, (this.lookPitch || 0) + dPitch)); if (this.yaw !== null && this.yaw !== undefined) this._orient(); }
  _orient() {
    const pt = Math.max(-1.45, Math.min(1.45, this.pitch + (this.lookPitch || 0)));
    this.camera.quaternion.setFromEuler(new THREE.Euler(pt, this.yaw + (this.lookYaw || 0), 0, 'YXZ'));
    this.camera.updateMatrixWorld();
  }

  /** place the camera for time t; dt drives the turn smoothing (deterministic for a fixed dt) */
  pose(t, dt = 1 / 30) {
    this.t = t;
    const u = this._u(t);
    const p = this.curve.getPointAt(u);
    // look at the average of the next few metres of path
    const tgt = new THREE.Vector3(); let n = 0;
    for (let k = 1; k <= 8; k++) {
      const uu = Math.min(1, u + (0.4 + LOOK * k / 8) / this.len);
      tgt.add(this.curve.getPointAt(uu)); n++;
    }
    tgt.divideScalar(n);
    const dx = tgt.x - p.x, dz = tgt.z - p.z;
    if (Math.hypot(dx, dz) > 0.15) {
      const want = this._bestYaw(new THREE.Vector3(p.x, p.y + this.eye, p.z), Math.atan2(-dx, -dz));
      if (this.yaw === null) this.yaw = want;
      let d = want - this.yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
      const step = Math.sign(d) * Math.min(Math.abs(d), MAX_TURN * dt, Math.abs(d) * Math.min(1, dt * 4));
      this.yaw += step;
    }
    if (this.yaw === null) this.yaw = 0;
    // eyes slightly up so the ceiling height reads; follow stair slope
    const wantPitch = 0.07 + Math.atan2(tgt.y - p.y, Math.max(0.6, Math.hypot(dx, dz))) * 0.6;
    this.pitch += (wantPitch - this.pitch) * Math.min(1, dt * 2.5);
    this.camera.position.set(p.x, p.y + this.eye, p.z);
    this._orient();
  }
  update(dt) {
    if (!this.playing) return;
    const t = Math.min(this.duration, this.t + dt);
    this.pose(t, dt);
    if (t >= this.duration) { this.playing = false; this.onEnd?.(); }
  }
}
