// WebXR immersive-ar session (Android Chrome / ARCore): hit-test reticle, place the
// building on a detected floor, one-finger move, two-finger rotate + pinch scale.
import * as THREE from 'three';
import { XREstimatedLight } from 'three/addons/webxr/XREstimatedLight.js';

export async function arSupported() {
  try { return !!(navigator.xr && await navigator.xr.isSessionSupported('immersive-ar')); } catch { return false; }
}

// Pure helpers (unit-tested): gesture math
export function twoFingerDelta(a0, b0, a1, b1) {
  const ang0 = Math.atan2(b0.y - a0.y, b0.x - a0.x), ang1 = Math.atan2(b1.y - a1.y, b1.x - a1.x);
  let dAng = ang1 - ang0;
  if (dAng > Math.PI) dAng -= 2 * Math.PI; if (dAng < -Math.PI) dAng += 2 * Math.PI;
  const d0 = Math.hypot(b0.x - a0.x, b0.y - a0.y), d1 = Math.hypot(b1.x - a1.x, b1.y - a1.y);
  return { rotate: -dAng, scale: d0 > 0 ? d1 / d0 : 1 };
}
export function scaleLabel(s) {
  if (Math.abs(s - 1) < 0.01) return '1:1';
  return s < 1 ? `1:${Math.round(1 / s)}` : `${s.toFixed(1)}:1`;
}

export class ARSession {
  constructor(app) {
    this.app = app; // { renderer, scene, camera, placement, overlay, onState(state), onEnd() }
    this.session = null; this.hitSource = null; this.placed = false;
    this.scale = 1; this.lockScale = false;
    this.reticle = new THREE.Mesh(
      new THREE.RingGeometry(0.12, 0.16, 40).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: 0xffe600 }),
    );
    this.reticle.matrixAutoUpdate = false; this.reticle.visible = false;
    this.lastHit = new THREE.Matrix4();
    this.ray = new THREE.Raycaster();
    this.touches = new Map();
  }
  async start(overlayRoot) {
    const { renderer, scene } = this.app;
    const session = await navigator.xr.requestSession('immersive-ar', {
      requiredFeatures: ['hit-test'],
      optionalFeatures: ['dom-overlay', 'light-estimation', 'local-floor'],
      domOverlay: { root: overlayRoot },
    });
    this.session = session;
    renderer.xr.enabled = true;
    renderer.xr.setReferenceSpaceType('local');
    await renderer.xr.setSession(session);
    const viewer = await session.requestReferenceSpace('viewer');
    this.hitSource = await session.requestHitTestSource({ space: viewer });
    scene.add(this.reticle);
    this.placed = false;
    this.app.placement.visible = false;
    // realistic light from the camera feed when the browser supports it
    try {
      this.xrLight = new XREstimatedLight(renderer);
      this.xrLight.addEventListener('estimationstart', () => {
        scene.add(this.xrLight);
        this.prevEnv = scene.environment;
        if (this.xrLight.environment) scene.environment = this.xrLight.environment;
      });
      this.xrLight.addEventListener('estimationend', () => { scene.remove(this.xrLight); scene.environment = this.prevEnv; });
    } catch { /* optional */ }
    this._onTouch = (e) => this._touch(e);
    for (const t of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) overlayRoot.addEventListener(t, this._onTouch, { passive: false });
    this.overlayRoot = overlayRoot;
    session.addEventListener('end', () => this._ended());
    this.app.onState('searching');
  }
  end() { this.session?.end(); }
  _ended() {
    const { renderer, scene } = this.app;
    for (const t of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) this.overlayRoot?.removeEventListener(t, this._onTouch);
    this.hitSource?.cancel?.(); this.hitSource = null;
    scene.remove(this.reticle);
    if (this.xrLight) { scene.remove(this.xrLight); if (this.prevEnv) scene.environment = this.prevEnv; this.xrLight.dispose?.(); }
    renderer.xr.enabled = false;
    this.session = null;
    this.app.onEnd();
  }
  frame(frame) {
    if (!frame || !this.hitSource) return;
    const ref = this.app.renderer.xr.getReferenceSpace();
    const hits = frame.getHitTestResults(this.hitSource);
    if (hits.length) {
      const pose = hits[0].getPose(ref);
      this.lastHit.fromArray(pose.transform.matrix);
      this.reticle.matrix.copy(this.lastHit);
      this.reticle.visible = !this.placed;
      if (!this.placed) this.app.onState('ready');
    } else {
      this.reticle.visible = false;
      if (!this.placed) this.app.onState('searching');
    }
  }
  cameraWorld() {
    const xrCam = this.app.renderer.xr.getCamera();
    return (xrCam.cameras && xrCam.cameras[0]) || xrCam;
  }
  place() {
    if (!this.reticle.visible && !this.placed) return false;
    const p = new THREE.Vector3().setFromMatrixPosition(this.lastHit);
    const cam = new THREE.Vector3().setFromMatrixPosition(this.cameraWorld().matrixWorld);
    const P = this.app.placement;
    P.position.copy(p);
    P.rotation.set(0, Math.atan2(cam.x - p.x, cam.z - p.z), 0);   // model front (+Z) faces the viewer
    P.scale.setScalar(this.scale);
    P.visible = true;
    this.placed = true; this.reticle.visible = false;
    this.app.onState('placed');
    return true;
  }
  reposition() { this.placed = false; this.app.placement.visible = false; this.app.onState('searching'); }
  setScale(s) { this.scale = s; if (this.placed) this.app.placement.scale.setScalar(s); this.app.onState(this.placed ? 'placed' : 'searching'); }
  // Moves the model so a model-local point (e.g. the entrance hall) is under the viewer, floor level at the real floor.
  putInside(localPoint) {
    if (!this.placed) return;
    const P = this.app.placement;
    this.setScale(1);
    const cam = new THREE.Vector3().setFromMatrixPosition(this.cameraWorld().matrixWorld);
    const floorY = P.position.y;
    const off = localPoint.clone().applyEuler(P.rotation);
    P.position.set(cam.x - off.x, floorY - localPoint.y, cam.z - off.z);
    this.app.onState('placed');
  }
  _groundPoint(x, y) {
    const cam = this.cameraWorld();
    const ndc = new THREE.Vector2((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
    this.ray.setFromCamera(ndc, cam);
    const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -this.app.placement.position.y);
    return this.ray.ray.intersectPlane(plane, new THREE.Vector3());
  }
  _touch(e) {
    if (!this.placed) return;
    if (e.target.closest('button,input,label,select,.panel')) return;
    e.preventDefault();
    const P = this.app.placement;
    const list = [...e.touches].map((t) => ({ id: t.identifier, x: t.clientX, y: t.clientY }));
    if (e.type === 'touchstart' || list.length !== this.touches.size) {
      this.touches = new Map(list.map((t) => [t.id, t]));
      this.dragStart = list.length === 1 ? this._groundPoint(list[0].x, list[0].y) : null;
      this.posStart = P.position.clone();
      return;
    }
    if (e.type !== 'touchmove') return;
    if (list.length === 1 && this.dragStart) {
      const g = this._groundPoint(list[0].x, list[0].y);
      if (g) P.position.set(this.posStart.x + g.x - this.dragStart.x, P.position.y, this.posStart.z + g.z - this.dragStart.z);
    } else if (list.length >= 2) {
      const [a1, b1] = list; const a0 = this.touches.get(a1.id), b0 = this.touches.get(b1.id);
      if (a0 && b0) {
        const d = twoFingerDelta(a0, b0, a1, b1);
        P.rotation.y += d.rotate;
        if (!this.lockScale) { this.scale = THREE.MathUtils.clamp(this.scale * d.scale, 0.002, 2); P.scale.setScalar(this.scale); }
        this.app.onState('placed');
      }
      this.touches = new Map(list.map((t) => [t.id, t]));
    }
  }
}
