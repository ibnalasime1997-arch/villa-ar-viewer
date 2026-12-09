// First-person walkthrough: drag to look, joystick / WASD to move, gravity and
// wall collision against the visible model (uses three-mesh-bvh for fast rays).
import * as THREE from 'three';

const EYE = 1.6, RADIUS = 0.3, STEP = 0.45, SPEED = 1.6, RUN = 3.2;

export class Walk {
  constructor(camera, dom, joyEl, getColliders) {
    this.camera = camera; this.dom = dom; this.joyEl = joyEl; this.getColliders = getColliders;
    this.enabled = false;
    this.feet = new THREE.Vector3();
    this.yaw = 0; this.pitch = 0;
    this.keys = new Set();
    this.joy = new THREE.Vector2();
    this.vy = 0;
    this.ray = new THREE.Raycaster(); this.ray.firstHitOnly = true;
    this._bind();
  }
  _bind() {
    let drag = null;
    this.dom.addEventListener('pointerdown', (e) => { if (!this.enabled) return; drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; this.dom.setPointerCapture?.(e.pointerId); });
    this.dom.addEventListener('pointermove', (e) => {
      if (!this.enabled || !drag || drag.id !== e.pointerId) return;
      const k = 0.0042;
      this.yaw -= (e.clientX - drag.x) * k; this.pitch -= (e.clientY - drag.y) * k;
      this.pitch = Math.max(-1.3, Math.min(1.3, this.pitch));
      drag.x = e.clientX; drag.y = e.clientY;
    });
    const end = () => { drag = null; };
    this.dom.addEventListener('pointerup', end); this.dom.addEventListener('pointercancel', end);
    addEventListener('keydown', (e) => { if (this.enabled && !e.target.closest?.('input,select')) this.keys.add(e.code); });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    // virtual joystick
    const knob = this.joyEl.querySelector('.knob');
    let jid = null;
    const setJ = (e) => {
      const r = this.joyEl.getBoundingClientRect();
      let x = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), y = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
      const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; }
      this.joy.set(x, -y);
      knob.style.transform = `translate(${x * 36}px,${y * 36}px)`;
    };
    this.joyEl.addEventListener('pointerdown', (e) => { e.stopPropagation(); jid = e.pointerId; this.joyEl.setPointerCapture(e.pointerId); setJ(e); });
    this.joyEl.addEventListener('pointermove', (e) => { if (e.pointerId === jid) setJ(e); });
    const jend = (e) => { if (e.pointerId !== jid) return; jid = null; this.joy.set(0, 0); knob.style.transform = ''; };
    this.joyEl.addEventListener('pointerup', jend); this.joyEl.addEventListener('pointercancel', jend);
  }
  start(feet, look) {
    this.enabled = true;
    this.feet.copy(feet); this.vy = 0;
    const d = new THREE.Vector3().subVectors(look, new THREE.Vector3(feet.x, feet.y + EYE, feet.z));
    this.yaw = Math.atan2(-d.x, -d.z);
    this.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
    this._snapToFloor(true);
    this._apply();
  }
  stop() { this.enabled = false; this.keys.clear(); this.joy.set(0, 0); }

  _cast(origin, dir, far) {
    this.ray.set(origin, dir); this.ray.far = far;
    const hits = this.ray.intersectObjects(this.getColliders(), false);
    return hits[0] || null;
  }
  _snapToFloor(force) {
    const o = new THREE.Vector3(this.feet.x, this.feet.y + (force ? 1.0 : STEP + 0.05), this.feet.z);
    const h = this._cast(o, new THREE.Vector3(0, -1, 0), force ? 4 : 50);
    return h;
  }
  update(dt) {
    if (!this.enabled) return;
    dt = Math.min(dt, 0.05);
    let fx = 0, fz = 0;
    const K = this.keys;
    if (K.has('KeyW') || K.has('ArrowUp')) fz += 1;
    if (K.has('KeyS') || K.has('ArrowDown')) fz -= 1;
    if (K.has('KeyA')) fx -= 1;
    if (K.has('KeyD')) fx += 1;
    if (K.has('ArrowLeft')) this.yaw += 1.8 * dt;
    if (K.has('ArrowRight')) this.yaw -= 1.8 * dt;
    fx += this.joy.x; fz += this.joy.y;
    const run = K.has('ShiftLeft') || K.has('ShiftRight') || Math.hypot(this.joy.x, this.joy.y) > 0.95;
    const len = Math.hypot(fx, fz);
    if (len > 0.05) {
      const sp = (run ? RUN : SPEED) * Math.min(1, len) * dt / len;
      const fwd = new THREE.Vector3(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
      const right = new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
      const move = fwd.multiplyScalar(fz * sp).add(right.multiplyScalar(fx * sp));
      // try full move, then slide along each axis
      for (const m of [move, new THREE.Vector3(move.x, 0, 0), new THREE.Vector3(0, 0, move.z)]) {
        if (m.lengthSq() < 1e-10) continue;
        if (this._free(m)) { this.feet.add(m); break; }
      }
    }
    // gravity / steps
    const h = this._snapToFloor(false);
    const floorY = h ? h.point.y : -Infinity;
    if (floorY > this.feet.y - 0.02 && floorY - this.feet.y <= STEP + 0.05) { this.feet.y = THREE.MathUtils.lerp(this.feet.y, floorY, Math.min(1, dt * 14)); this.vy = 0; }
    else {
      this.vy -= 9.8 * dt;
      this.feet.y = Math.max(this.feet.y + this.vy * dt, floorY === -Infinity ? 0 : floorY);
      if (this.feet.y <= floorY + 1e-3) this.vy = 0;
      if (floorY === -Infinity && this.feet.y <= 0) { this.feet.y = 0; this.vy = 0; }
    }
    this._apply();
  }
  _free(m) {
    const dir = m.clone().normalize();
    const far = RADIUS + m.length();
    for (const hgt of [STEP + 0.05, 1.0, 1.7]) {
      const o = new THREE.Vector3(this.feet.x, this.feet.y + hgt, this.feet.z);
      if (this._cast(o, dir, far)) return false;
    }
    return true;
  }
  _apply() {
    this.camera.position.set(this.feet.x, this.feet.y + EYE, this.feet.z);
    this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
  }
}
