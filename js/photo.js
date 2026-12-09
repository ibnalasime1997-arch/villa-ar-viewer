// "Render" button: progressive GPU path tracing of the current view (global
// illumination, soft shadows, real reflections) with three-gpu-pathtracer.
import * as THREE from 'three';
import { WebGLPathTracer, DenoiseMaterial } from 'three-gpu-pathtracer';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

export class PhotoRender {
  constructor(renderer, { mobile = false } = {}) {
    this.renderer = renderer; this.mobile = mobile; this.active = false; this.pt = null;
    this.target = mobile ? 160 : 400;   // samples for a clean image
  }
  _init() {
    const pt = new WebGLPathTracer(this.renderer);
    pt.tiles.set(this.mobile ? 3 : 2, this.mobile ? 3 : 2);
    pt.bounces = this.mobile ? 4 : 5;
    pt.transmissiveBounces = 6;
    pt.filterGlossyFactor = 0.35;
    pt.renderDelay = 0; pt.fadeDuration = 0; pt.minSamples = 1;
    pt.dynamicLowRes = false;
    pt.renderScale = this.mobile ? 0.55 : Math.min(1, 1.25 / Math.max(1, devicePixelRatio));
    // edge-aware denoise on top of the accumulated samples (eases off as the image converges)
    this.dq = new FullScreenQuad(new DenoiseMaterial({ map: null, blending: THREE.NoBlending, premultipliedAlpha: this.renderer.getContextAttributes().premultipliedAlpha }));
    pt.renderToCanvasCallback = (target, r, quad) => {
      const m = this.dq.material, n = this.samples;
      m.map = target.texture; m.opacity = quad.material.opacity;
      m.sigma = this.dnSigma ?? (n < 16 ? 6 : n < 64 ? 5 : n < 200 ? 4 : 3); m.kSigma = 1; m.threshold = this.dnThresh ?? (n < 64 ? 0.25 : n < 200 ? 0.15 : 0.08);
      const ac = r.autoClear; r.autoClear = false; this.dq.render(r); r.autoClear = ac;
    };
    this.pt = pt;
  }
  /** builds the scene BVH (a few seconds), then samples accumulate every frame */
  async start(scene, camera, equirect) {
    if (!this.pt) this._init();
    this.scene = scene; this.camera = camera;
    // the path tracer needs the raw equirect HDR (not the PMREM cube) for image-based light
    this.savedEnv = scene.environment;
    this.savedExposure = this.renderer.toneMappingExposure;
    this.hidden = [];
    // small point lights make fireflies in a path tracer: indoors the light comes from the
    // daylight, the emissive ceiling coves and downlights instead (they are real geometry)
    scene.traverse((o) => { if (o.isPointLight && o.visible) { o.visible = false; this.hidden.push(o); } });
    if (this.interior) {
      this.renderer.toneMappingExposure = this.savedExposure * 2.2;
      // indoors, daylight through thin alpha glass converges far too slowly; render the panes as open
      scene.traverse((o) => { if (o.isMesh && o.visible && /Glass/.test(o.material?.name || '')) { o.visible = false; this.hidden.push(o); } });
    }
    if (equirect) scene.environment = equirect;
    camera.updateMatrixWorld();
    this.pt.setScene(scene, camera);
    this.active = true; this.t0 = performance.now();
  }
  step() { if (this.active && !this.done) this.pt.renderSample(); }
  get done() { return this.pt ? this.pt.samples >= this.target : false; }
  get samples() { return this.pt ? Math.floor(this.pt.samples) : 0; }
  get progress() { return Math.min(1, this.samples / this.target); }
  stop() {
    this.active = false;
    for (const o of this.hidden || []) o.visible = true; this.hidden = [];
    if (this.savedExposure !== undefined) { this.renderer.toneMappingExposure = this.savedExposure; this.savedExposure = undefined; }
    if (this.scene && this.savedEnv !== undefined) { this.scene.environment = this.savedEnv; this.savedEnv = undefined; }
  }
  snapshot() { return this.renderer.domElement.toDataURL('image/png'); }
}
