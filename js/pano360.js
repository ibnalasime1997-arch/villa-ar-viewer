// 360° tour player: the recorded equirect video is mapped inside a sphere; drag (or turn
// the phone with the compass button) to look anywhere while the walk keeps playing.
import * as THREE from 'three';

export class Pano360 {
  constructor(root, { t }) {
    this.root = root; this.t = t;
    this.canvas = root.querySelector('canvas');
    this.video = document.createElement('video');
    Object.assign(this.video, { playsInline: true, crossOrigin: 'anonymous', preload: 'auto', muted: true });
    this.video.setAttribute('playsinline', ''); this.video.setAttribute('webkit-playsinline', '');
    this.yaw = 0; this.pitch = 0; this.fov = 80; this.gyro = null; this.running = false;
    this._bind();
  }
  _init() {
    if (this.renderer) return;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: false });
    r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.outputColorSpace = THREE.SRGBColorSpace;
    this.scene = new THREE.Scene();
    this.cam = new THREE.PerspectiveCamera(this.fov, 1, 0.1, 100);
    this.tex = new THREE.VideoTexture(this.video); this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.minFilter = THREE.LinearFilter; this.tex.generateMipmaps = false;
    const g = new THREE.SphereGeometry(10, 96, 64); g.scale(-1, 1, 1);   // view from inside
    this.scene.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: this.tex })));
  }
  _bind() {
    const c = this.canvas; let d = null, pinch = null;
    c.addEventListener('pointerdown', (e) => { d = { x: e.clientX, y: e.clientY, id: e.pointerId }; c.setPointerCapture?.(e.pointerId); });
    c.addEventListener('pointermove', (e) => {
      if (!d || e.pointerId !== d.id) return;
      const k = (this.fov * Math.PI / 180) / c.clientHeight;
      this.yaw += (e.clientX - d.x) * k; this.pitch = Math.max(-1.4, Math.min(1.4, this.pitch + (e.clientY - d.y) * k));
      d.x = e.clientX; d.y = e.clientY;
    });
    const up = () => { d = null; }; c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up);
    c.addEventListener('wheel', (e) => { e.preventDefault(); this.setFov(this.fov + e.deltaY * 0.05); }, { passive: false });
    c.addEventListener('touchstart', (e) => { if (e.touches.length === 2) pinch = { d: this._td(e), f: this.fov }; }, { passive: true });
    c.addEventListener('touchmove', (e) => { if (pinch && e.touches.length === 2) this.setFov(pinch.f * pinch.d / this._td(e)); }, { passive: true });
    c.addEventListener('touchend', () => { pinch = null; });
    c.addEventListener('dblclick', () => { this.yaw = 0; this.pitch = 0; });
  }
  _td(e) { return Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY) || 1; }
  setFov(f) { this.fov = Math.max(40, Math.min(110, f)); }
  async toggleGyro() {
    if (this.gyro) { removeEventListener('deviceorientation', this.gyro); this.gyro = null; return false; }
    try { if (typeof DeviceOrientationEvent !== 'undefined' && DeviceOrientationEvent.requestPermission) { if (await DeviceOrientationEvent.requestPermission() !== 'granted') return false; } } catch { return false; }
    const zee = new THREE.Vector3(0, 0, 1), q1 = new THREE.Quaternion(-Math.sqrt(0.5), 0, 0, Math.sqrt(0.5)), eu = new THREE.Euler();
    let base = null;
    this.gyro = (e) => {
      if (e.alpha === null) return;
      const D = THREE.MathUtils.DEG2RAD, orient = (screen.orientation?.angle || window.orientation || 0) * D;
      eu.set(e.beta * D, e.alpha * D, -e.gamma * D, 'YXZ');
      const q = new THREE.Quaternion().setFromEuler(eu).multiply(q1).multiply(new THREE.Quaternion().setFromAxisAngle(zee, -orient));
      const f = new THREE.Euler().setFromQuaternion(q, 'YXZ');
      if (base === null) base = f.y - this.yaw;
      this.yaw = f.y - base; this.pitch = Math.max(-1.4, Math.min(1.4, f.x));
    };
    addEventListener('deviceorientation', this.gyro);
    return true;
  }
  open(src) {
    this._init(); this.root.hidden = false;
    if (src && this.video.getAttribute('src') !== src) { this.video.src = src; this.yaw = 0; this.pitch = 0; }
    this.video.play().catch(() => {});
    if (!this.running) { this.running = true; this._loop(); }
  }
  close() { this.video.pause(); this.root.hidden = true; this.running = false; if (this.gyro) this.toggleGyro(); }
  _loop() {
    if (!this.running) return;
    requestAnimationFrame(() => this._loop());
    const c = this.canvas, w = c.clientWidth, h = c.clientHeight;
    if (c.width !== Math.round(w * this.renderer.getPixelRatio()) || c.height !== Math.round(h * this.renderer.getPixelRatio())) this.renderer.setSize(w, h, false);
    this.cam.aspect = w / h; this.cam.fov = this.fov; this.cam.updateProjectionMatrix();
    this.cam.rotation.set(this.pitch, this.yaw + Math.PI / 2, 0, "YXZ");   // equirect centre (u = 0.5) sits on -X
    this.renderer.render(this.scene, this.cam);
    this.onTick?.(this.video);
  }
}
