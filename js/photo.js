// "Render" button: progressive GPU path tracing of the current view (global
// illumination, soft shadows, real reflections) with three-gpu-pathtracer.
import * as THREE from 'three';
import { WebGLPathTracer, DenoiseMaterial } from 'three-gpu-pathtracer';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

export class PhotoRender {
  constructor(renderer, { mobile = false } = {}) {
    this.renderer = renderer; this.mobile = mobile; this.active = false; this.pt = null;
    this.target = mobile ? 320 : 640;   // samples for a clean image
  }
  _init() {
    const pt = new WebGLPathTracer(this.renderer);
    pt.tiles.set(this.mobile ? 3 : 2, this.mobile ? 3 : 2);
    pt.bounces = this.mobile ? 4 : 5;
    pt.transmissiveBounces = 6;
    pt.filterGlossyFactor = 0.35;
    pt.renderDelay = 0; pt.fadeDuration = 0; pt.minSamples = 1;
    pt.dynamicLowRes = false;
    pt.renderScale = 1;   // full device resolution (renderer pixel ratio is capped at 2)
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
      this.renderer.toneMappingExposure = this.savedExposure * 3.0;
      // indoors, daylight through thin alpha glass converges far too slowly; render the panes as open
      scene.traverse((o) => { if (o.isMesh && o.visible && /Glass/.test(o.material?.name || '')) { o.visible = false; this.hidden.push(o); } });
    }
    // the sky HDR has no sun: bake a sun disc into a copy, aimed like the scene's directional light,
    // and hide that light (the path tracer importance-samples the disc: soft, physically lit sun)
    const sun = this.sunLight || null;
    if (equirect && sun && sun.visible && sun.intensity > 0) {
      scene.environment = this._sunEnv(equirect, sun);
      sun.visible = false; this.hidden.push(sun);
    } else if (equirect) scene.environment = equirect;
    camera.updateMatrixWorld();
    this.pt.setScene(scene, camera);
    this.active = true; this.t0 = performance.now();
  }
  _sunEnv(src, sun) {
    const { width: W, height: H, data } = src.image;
    const half = data instanceof Uint16Array, F = THREE.DataUtils;
    const out = new Float32Array(W * H * 4);
    for (let i = 0; i < W * H; i++) for (let c = 0; c < 4; c++) out[i * 4 + c] = half ? F.fromHalfFloat(data[i * 4 + c]) : data[i * 4 + c];
    const d = sun.position.clone().sub(sun.target.position).normalize();
    const R = THREE.MathUtils.degToRad(0.8), col = sun.color;
    // spread the light's irradiance over the disc: E = sum(L * dOmega)
    const px = [];
    let omega = 0;
    const v0 = Math.asin(d.y) / Math.PI + 0.5, r0 = Math.round((1 - v0) * H);
    for (let r = Math.max(0, r0 - 6); r < Math.min(H, r0 + 7); r++) for (let c = 0; c < W; c++) {
      const u = (c + 0.5) / W, v = 1 - (r + 0.5) / H;
      const phi = (u - 0.5) * 2 * Math.PI, el = (v - 0.5) * Math.PI;
      const x = Math.cos(phi) * Math.cos(el), z = Math.sin(phi) * Math.cos(el), y = Math.sin(el);
      if (Math.acos(Math.min(1, x * d.x + y * d.y + z * d.z)) > R) continue;
      const dO = (2 * Math.PI / W) * (Math.PI / H) * Math.cos(el); px.push(r * W + c); omega += dO;
    }
    const L = omega > 0 ? sun.intensity / omega : 0;
    for (const i of px) { out[i * 4] += L * col.r; out[i * 4 + 1] += L * col.g; out[i * 4 + 2] += L * col.b; }
    const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.FloatType);
    t.mapping = THREE.EquirectangularReflectionMapping; t.flipY = src.flipY; t.colorSpace = THREE.LinearSRGBColorSpace;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true;
    this.sunEnvTex?.dispose(); this.sunEnvTex = t;
    return t;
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
