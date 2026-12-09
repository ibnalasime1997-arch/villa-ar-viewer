// Detailed interior items (furniture, kitchen, sanitary ware, curtains, plants).
// tools/interiors.py decides what goes where from the floor plans; this file
// builds each item in local space (width on X, depth on Z, facing +Z) and
// places it at {x, y, z} turned to face (fx, fz).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

let rs = 7;
const rnd = () => ((rs = (rs * 16807) % 2147483647) / 2147483647);

// ---- primitive helpers (local coordinates, y up from the floor) ----
const box = (w, h, d, x = 0, y = 0, z = 0) => { const g = new THREE.BoxGeometry(w, h, d); g.translate(x, y + h / 2, z); return g; };
const rbox = (w, h, d, r, x = 0, y = 0, z = 0) => { const g = new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2, h / 2, d / 2) * 0.999); g.translate(x, y + h / 2, z); return g; };
const cyl = (r0, r1, h, x = 0, y = 0, z = 0, n = 24) => { const g = new THREE.CylinderGeometry(r0, r1, h, n); g.translate(x, y + h / 2, z); return g; };
const ell = (rx, rz, h, x = 0, y = 0, z = 0) => { const g = new THREE.CylinderGeometry(1, 1, h, 32); g.scale(rx, 1, rz); g.translate(x, y + h / 2, z); return g; };
const bar = (r, len, axis, x, y, z, n = 16) => { const g = new THREE.CylinderGeometry(r, r, len, n); if (axis === 'x') g.rotateZ(Math.PI / 2); if (axis === 'z') g.rotateX(Math.PI / 2); g.translate(x, y, z); return g; };
const sph = (r, x, y, z, sx = 1, sy = 1, sz = 1) => { const g = new THREE.SphereGeometry(r, 16, 12); g.scale(sx, sy, sz); g.translate(x, y, z); return g; };

// ---- item builders: return [[matKey, geometry], ...] ----
const B = {
  bed({ w, d }) {
    const o = [];
    o.push(['upholstery', rbox(w + 0.12, 1.15, 0.12, 0.04, 0, 0.0, -d / 2 + 0.06)]);                 // headboard
    o.push(['upholstery', rbox(w + 0.06, 0.32, d - 0.08, 0.03, 0, 0.08, 0.04)]);                     // base
    o.push(['metal_black', box(w - 0.2, 0.08, d - 0.3, 0, 0, 0.04)]);                               // recessed plinth
    o.push(['linen', rbox(w - 0.04, 0.24, d - 0.2, 0.08, 0, 0.4, 0.04)]);                            // mattress
    o.push(['linen', rbox(w + 0.02, 0.06, d * 0.62, 0.03, 0, 0.6, d * 0.17)]);                       // duvet
    o.push(['throw', rbox(w + 0.04, 0.04, 0.45, 0.02, 0, 0.64, d / 2 - 0.35)]);                      // throw
    const n = w > 1.3 ? 2 : 1;
    for (let k = 0; k < n; k++) {
      const px = n === 1 ? 0 : (k - 0.5) * (w * 0.48);
      o.push(['linen', rbox(Math.min(0.7, w * 0.44), 0.16, 0.4, 0.07, px, 0.62, -d / 2 + 0.38)]);
      o.push(['throw', rbox(0.42, 0.13, 0.12, 0.05, px, 0.66, -d / 2 + 0.62)]);
    }
    return o;
  },
  night({ w = 0.5 }) {
    return [['lacquer_wood', box(w, 0.48, 0.42, 0, 0.06, 0)], ['metal_black', box(w * 0.6, 0.06, 0.3, 0, 0, 0)],
      ['metal_black', box(w * 0.5, 0.012, 0.01, 0, 0.36, 0.212)],
      ['brass', cyl(0.06, 0.08, 0.3, 0, 0.54, -0.02)], ['lampshade', cyl(0.12, 0.16, 0.22, 0, 0.84, -0.02)]];
  },
  wardrobe({ w, d = 0.6, h = 2.5 }) {
    const o = [['lacquer_white', box(w, h - 0.08, d, 0, 0.08, 0)], ['metal_black', box(w - 0.04, 0.08, d - 0.06, 0, 0, -0.03)]];
    const n = Math.max(2, Math.round(w / 0.55));
    for (let k = 1; k < n; k++) o.push(['metal_black', box(0.006, h - 0.12, 0.004, -w / 2 + (k * w) / n, 0.1, d / 2 + 0.001)]);
    for (let k = 0; k < n; k++) {
      const x = -w / 2 + ((k + 0.5) * w) / n + (k % 2 ? -1 : 1) * (w / n) * 0.38;
      o.push(['brass', box(0.018, 0.5, 0.025, x, 0.95, d / 2 + 0.012)]);
    }
    return o;
  },
  sofa({ w, d = 0.95, seats }) {
    const o = [], arm = 0.2, sh = 0.42;
    o.push(['upholstery', rbox(w, 0.28, d, 0.04, 0, 0.1, 0)]);
    o.push(['metal_black', box(w - 0.1, 0.1, d - 0.1, 0, 0, 0)]);
    o.push(['upholstery', rbox(arm, 0.62 - 0.1, d, 0.05, -w / 2 + arm / 2, 0.1, 0)]);
    o.push(['upholstery', rbox(arm, 0.62 - 0.1, d, 0.05, w / 2 - arm / 2, 0.1, 0)]);
    o.push(['upholstery', rbox(w - 2 * arm, 0.45, 0.2, 0.06, 0, 0.38, -d / 2 + 0.1)]);
    const n = seats || Math.max(1, Math.round((w - 2 * arm) / 0.75));
    const cw = (w - 2 * arm) / n;
    for (let k = 0; k < n; k++) {
      const x = -w / 2 + arm + cw * (k + 0.5);
      o.push(['cushion', rbox(cw - 0.02, 0.16, d - 0.3, 0.06, x, 0.36, 0.1)]);
      o.push(['cushion', rbox(cw - 0.04, 0.42, 0.18, 0.08, x, sh + 0.06, -d / 2 + 0.3)]);
    }
    if (w > 1.6) { o.push(['throw', rbox(0.42, 0.4, 0.12, 0.06, -w / 2 + arm + 0.3, sh + 0.1, -d / 2 + 0.42)]); o.push(['accent', rbox(0.42, 0.4, 0.12, 0.06, w / 2 - arm - 0.3, sh + 0.1, -d / 2 + 0.42)]); }
    return o;
  },
  armchair({ w = 0.8, d = 0.85 }) { return B.sofa({ w, d, seats: 1 }); },
  jalsa({ w, d = 0.75 }) {   // Arabic floor seating: base cushion + back cushions + arm bolsters
    const o = [['upholstery', rbox(w, 0.18, d, 0.05, 0, 0, 0)], ['cushion', rbox(w - 0.04, 0.08, d - 0.12, 0.04, 0, 0.17, 0.05)]];
    const n = Math.max(1, Math.round(w / 0.8));
    for (let k = 0; k < n; k++) o.push(['upholstery', rbox(w / n - 0.04, 0.5, 0.16, 0.07, -w / 2 + (k + 0.5) * (w / n), 0.18, -d / 2 + 0.08)]);
    for (let k = 0; k <= n; k++) o.push(['accent', bar(0.1, d - 0.2, 'z', -w / 2 + (k * w) / n, 0.3, 0.05)]);
    return o;
  },
  coffee({ w = 1.2, d = 0.7 }) {
    return [['quartz', rbox(w, 0.04, d, 0.015, 0, 0.38, 0)], ['metal_black', box(w * 0.7, 0.36, 0.06, 0, 0.02, 0)], ['metal_black', box(w * 0.75, 0.02, d * 0.6, 0, 0, 0)],
      ['brass', cyl(0.07, 0.05, 0.16, w * 0.22, 0.42, 0)], ['leaf', sph(0.1, w * 0.22, 0.6, 0, 1, 0.8, 1)]];
  },
  side({ w = 0.5 }) { return [['quartz', cyl(w / 2, w / 2, 0.03, 0, 0.52, 0)], ['metal_black', cyl(0.025, 0.025, 0.52, 0, 0, 0, 8)], ['metal_black', cyl(0.18, 0.18, 0.02, 0, 0, 0)]]; },
  rug({ w, d }) { return [['rug', rbox(w, 0.012, d, 0.005, 0, 0.001, 0)]]; },
  tvwall({ w, h = 2.6 }) {
    const o = [['wood_panel', box(w, h, 0.04, 0, 0, -0.02)]];
    const uw = Math.min(w - 0.2, 2.4);
    o.push(['lacquer_white', box(uw, 0.42, 0.45, 0, 0.18, 0.2)], ['metal_black', box(uw - 0.1, 0.16, 0.4, 0, 0, 0.18)]);
    const tw = Math.min(1.65, uw * 0.8);
    o.push(['tv', box(tw, tw * 0.57, 0.035, 0, 0.95, 0.04)]);
    o.push(['led', box(uw, 0.012, 0.02, 0, 0.6, 0.43)]);
    return o;
  },
  dining({ w, d }) {
    const o = [['quartz', rbox(w, 0.05, d, 0.02, 0, 0.72, 0)], ['lacquer_wood', box(w * 0.55, 0.06, d * 0.4, 0, 0.66, 0)]];
    o.push(['metal_black', box(0.08, 0.66, d * 0.5, -w * 0.3, 0, 0)], ['metal_black', box(0.08, 0.66, d * 0.5, w * 0.3, 0, 0)]);
    const n = Math.max(2, Math.floor((w - 0.2) / 0.62));
    for (let k = 0; k < n; k++) {
      const x = -w / 2 + 0.1 + ((k + 0.5) * (w - 0.2)) / n;
      for (const s of [-1, 1]) o.push(...place(B.chair({}), x, 0, s * (d / 2 + 0.25), 0, -s));
    }
    if (d > 0.95) for (const s of [-1, 1]) o.push(...place(B.chair({}), s * (w / 2 + 0.25), 0, 0, -s, 0));
    o.push(['glass_vase', cyl(0.07, 0.09, 0.28, 0, 0.77, 0)], ['leaf', sph(0.16, 0, 1.12, 0, 1, 0.8, 1)]);
    return o;
  },
  chair() {
    return [['upholstery', rbox(0.46, 0.08, 0.46, 0.03, 0, 0.42, 0)], ['upholstery', rbox(0.46, 0.5, 0.07, 0.03, 0, 0.48, -0.2)],
      ['metal_black', box(0.03, 0.42, 0.03, -0.2, 0, -0.2)], ['metal_black', box(0.03, 0.42, 0.03, 0.2, 0, -0.2)],
      ['metal_black', box(0.03, 0.42, 0.03, -0.2, 0, 0.2)], ['metal_black', box(0.03, 0.42, 0.03, 0.2, 0, 0.2)]];
  },
  sideboard({ w, d = 0.45 }) {
    const o = [['lacquer_wood', box(w, 0.7, d, 0, 0.12, 0)], ['metal_black', box(w - 0.1, 0.12, d - 0.06, 0, 0, -0.03)]];
    const n = Math.max(2, Math.round(w / 0.5));
    for (let k = 1; k < n; k++) o.push(['metal_black', box(0.006, 0.66, 0.004, -w / 2 + (k * w) / n, 0.14, d / 2 + 0.001)]);
    o.push(['brass', cyl(0.12, 0.09, 0.08, -w * 0.25, 0.82, 0)], ['glass_vase', cyl(0.06, 0.08, 0.35, w * 0.3, 0.82, 0)]);
    o.push(['mirror', box(Math.min(w, 1.4), 0.9, 0.02, 0, 1.2, -d / 2 + 0.01)], ['brass', box(Math.min(w, 1.4) + 0.06, 0.96, 0.015, 0, 1.17, -d / 2)]);
    return o;
  },
  plant({ h = 1.4 }) {
    const o = [['pot', cyl(0.2, 0.16, 0.42, 0, 0, 0)], ['soil', cyl(0.18, 0.18, 0.02, 0, 0.4, 0)]];
    o.push(['trunk', cyl(0.02, 0.03, h - 0.5, 0, 0.4, 0, 6)]);
    for (let k = 0; k < 9; k++) {
      const a = k * 2.4, r = 0.12 + rnd() * 0.18, y = 0.8 + (k / 9) * (h - 0.8);
      o.push(['leaf', sph(0.16 + rnd() * 0.06, Math.cos(a) * r, y, Math.sin(a) * r, 1.3, 0.55, 1)]);
    }
    return o;
  },
  curtain({ w, h }) {   // two gathered sheer panels at the sides of a window + a dark rod
    const o = [['metal_black', bar(0.012, w + 0.3, 'x', 0, h, 0, 8)]];
    for (const s of [-1, 1]) {
      const pw = Math.max(0.35, w * 0.22), g = new THREE.PlaneGeometry(pw, h - 0.04, 24, 1);
      const p = g.attributes.position;
      for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin((p.getX(i) / pw) * Math.PI * 7) * 0.035);
      g.computeVertexNormals(); g.translate(s * (w / 2 + 0.15 - pw / 2), (h - 0.04) / 2 + 0.02, 0);
      o.push(['curtain', g]);
    }
    return o;
  },
  toilet() {
    return [['ceramic', ell(0.18, 0.25, 0.36, 0, 0.02, 0.07)], ['ceramic', ell(0.2, 0.27, 0.04, 0, 0.38, 0.07)],
      ['ceramic', rbox(0.38, 0.4, 0.17, 0.04, 0, 0.36, -0.2)], ['chrome', box(0.1, 0.01, 0.05, 0, 0.765, -0.2)], ['ceramic', ell(0.12, 0.14, 0.12, 0, 0, 0)]];
  },
  vanity({ w }) {
    const o = [['lacquer_wood', box(w, 0.42, 0.5, 0, 0.38, 0)], ['quartz', box(w, 0.04, 0.52, 0, 0.8, 0.01)]];
    const n = w > 1.3 ? 2 : 1;
    for (let k = 0; k < n; k++) {
      const x = n === 1 ? 0 : (k - 0.5) * w * 0.5;
      o.push(['ceramic', ell(0.24, 0.17, 0.12, x, 0.84, 0.02)], ['basin_in', ell(0.2, 0.13, 0.005, x, 0.955, 0.02)]);
      o.push(['chrome', cyl(0.018, 0.018, 0.22, x, 0.84, -0.2, 12)], ['chrome', box(0.025, 0.025, 0.14, x, 1.04, -0.13)]);
    }
    o.push(['mirror', box(w, 0.95, 0.02, 0, 1.05, -0.24)], ['led', box(w, 0.015, 0.03, 0, 2.02, -0.22)]);
    return o;
  },
  shower({ w, d }) {
    const o = [['ceramic', box(w, 0.05, d, 0, 0, 0)], ['chrome', box(0.12, 0.004, 0.12, 0, 0.051, 0)]];
    o.push(['shower_glass', box(w, 2.0, 0.01, 0, 0.05, d / 2)], ['chrome', box(w, 0.03, 0.03, 0, 2.03, d / 2)]);
    o.push(['chrome', bar(0.012, 0.3, 'z', 0, 2.17, -d / 2 + 0.15, 8)]);
    o.push(['chrome', cyl(0.13, 0.13, 0.015, 0, 2.15, -d / 2 + 0.3)]);
    o.push(['chrome', box(0.07, 0.2, 0.05, 0.25, 1.0, -d / 2 + 0.025)]);
    return o;
  },
  bathtub({ w, d }) {
    const sh = new THREE.Shape([new THREE.Vector2(-w / 2, -d / 2), new THREE.Vector2(w / 2, -d / 2), new THREE.Vector2(w / 2, d / 2), new THREE.Vector2(-w / 2, d / 2)]);
    const r = Math.min(0.25, d / 2 - 0.08);
    const hole = new THREE.Path(); hole.absellipse(0, 0, w / 2 - 0.08, r, 0, Math.PI * 2, false); sh.holes.push(hole);
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.5, bevelEnabled: false, curveSegments: 32 }); g.rotateX(-Math.PI / 2);
    return [['ceramic', g], ['ceramic', box(w - 0.1, 0.1, d - 0.1, 0, 0, 0)], ['water_tub', ell(w / 2 - 0.08, r, 0.01, 0, 0.36, 0)], ['chrome', cyl(0.02, 0.02, 0.25, 0, 0.5, -d / 2 + 0.05, 8)]];
  },
  towel() { return [['chrome', box(0.6, 0.02, 0.06, 0, 1.25, 0)], ['linen', rbox(0.5, 0.55, 0.04, 0.02, 0, 0.75, 0.03)]]; },
  kbase({ w, sink = null, cook = null }) {   // kitchen base run: carcass, plinth, worktop, doors, handles
    const o = [['lacquer_white', box(w, 0.76, 0.58, 0, 0.1, 0)], ['metal_black', box(w, 0.1, 0.5, 0, 0, -0.04)], ['quartz', box(w, 0.04, 0.62, 0, 0.86, 0.02)]];
    o.push(['metal_black', box(w, 0.02, 0.004, 0, 0.82, 0.291)]);
    const n = Math.max(1, Math.round(w / 0.6));
    for (let k = 1; k < n; k++) o.push(['metal_black', box(0.005, 0.7, 0.004, -w / 2 + (k * w) / n, 0.1, 0.291)]);
    if (sink !== null) { o.push(['stainless', box(0.8, 0.006, 0.45, sink, 0.9, 0.02)], ['chrome', cyl(0.02, 0.02, 0.32, sink, 0.9, -0.22, 12)], ['chrome', box(0.025, 0.025, 0.2, sink, 1.2, -0.13)]); }
    if (cook !== null) { o.push(['black_glass', box(0.86, 0.008, 0.52, cook, 0.9, 0.02)]); for (const [a, b] of [[-0.22, -0.1], [0.22, -0.1], [-0.22, 0.14], [0.22, 0.14]]) o.push(['metal_black', cyl(0.1, 0.1, 0.002, cook + a, 0.909, b + 0.02)]); o.push(['stainless', box(0.6, 0.6, 0.02, cook, 0.12, 0.3)]); }
    return o;
  },
  kupper({ w }) {
    const o = [['lacquer_wood', box(w, 0.72, 0.36, 0, 1.5, 0)], ['led', box(w, 0.012, 0.03, 0, 1.495, 0.12)]];
    const n = Math.max(1, Math.round(w / 0.6));
    for (let k = 1; k < n; k++) o.push(['metal_black', box(0.005, 0.7, 0.004, -w / 2 + (k * w) / n, 1.51, 0.181)]);
    return o;
  },
  hood() { return [['stainless', box(0.9, 0.08, 0.5, 0, 1.6, 0)], ['stainless', box(0.3, 0.75, 0.25, 0, 1.68, -0.1)]]; },
  tall({ w = 0.9, fridge = true }) {
    const o = [[fridge ? 'stainless' : 'lacquer_white', box(w, 2.2, 0.64, 0, 0, 0)]];
    o.push(['metal_black', box(0.005, 2.1, 0.004, 0, 0.05, 0.321)]);
    if (fridge) o.push(['chrome', box(0.02, 0.9, 0.03, -0.05, 0.8, 0.34)], ['chrome', box(0.02, 0.9, 0.03, 0.05, 0.8, 0.34)]);
    return o;
  },
  island({ w, d }) {
    const o = [['lacquer_wood', box(w - 0.3, 0.76, d - 0.3, 0, 0.1, 0)], ['metal_black', box(w - 0.4, 0.1, d - 0.4, 0, 0, 0)], ['quartz', box(w, 0.05, d, 0, 0.86, 0)]];
    const n = Math.max(2, Math.floor(w / 0.6));
    for (let k = 0; k < n; k++) {
      const x = -w / 2 + ((k + 0.5) * w) / n;
      o.push(['upholstery', cyl(0.19, 0.19, 0.07, x, 0.66, d / 2 + 0.3)], ['metal_black', cyl(0.025, 0.025, 0.66, x, 0, d / 2 + 0.3, 8)], ['metal_black', cyl(0.2, 0.2, 0.015, x, 0, d / 2 + 0.3)]);
    }
    return o;
  },
  washer() { return [['ceramic', rbox(0.6, 0.85, 0.6, 0.02, 0, 0, 0)], ['black_glass', bar(0.2, 0.03, 'z', 0, 0.45, 0.3)], ['chrome', bar(0.22, 0.012, 'z', 0, 0.45, 0.302)]]; },
  shelves({ w, d = 0.45, h = 2.2 }) {
    const o = [['metal_black', box(0.03, h, d, -w / 2, 0, 0)], ['metal_black', box(0.03, h, d, w / 2, 0, 0)]];
    for (let k = 0; k < 5; k++) {
      const y = 0.1 + k * (h - 0.2) / 4;
      o.push(['lacquer_wood', box(w, 0.025, d, 0, y, 0)]);
      if (k < 4) for (let j = 0; j < Math.floor(w / 0.45); j++) if (rnd() > 0.3) o.push([rnd() > 0.5 ? 'carton' : 'linen', box(0.35, 0.18 + rnd() * 0.15, d * 0.8, -w / 2 + 0.25 + j * 0.45, y + 0.025, 0)]);
    }
    return o;
  },
  fireplace({ w = 1.6 }) {
    return [['quartz', box(w, 1.2, 0.4, 0, 0, 0)], ['metal_black', box(w * 0.6, 0.55, 0.05, 0, 0.25, 0.18)], ['fire', box(w * 0.45, 0.18, 0.06, 0, 0.3, 0.16)],
      ['quartz', box(w + 0.2, 0.05, 0.48, 0, 1.2, 0.02)], ['quartz', box(w * 0.7, 1.3, 0.3, 0, 1.25, -0.05)], ['brass', cyl(0.06, 0.05, 0.2, -w * 0.3, 1.25, 0.1)], ['brass', cyl(0.06, 0.05, 0.14, w * 0.3, 1.25, 0.1)]];
  },
  coffeebar({ w }) {
    const o = B.kbase({ w }); o.push(...B.kupper({ w }));
    o.push(['stainless', rbox(0.4, 0.42, 0.38, 0.03, -w / 2 + 0.4, 0.9, -0.05)], ['metal_black', box(0.3, 0.05, 0.2, -w / 2 + 0.4, 1.06, 0.12)]);
    for (let k = 0; k < 4; k++) o.push(['ceramic', cyl(0.035, 0.03, 0.08, -w / 2 + 0.85 + k * 0.1, 0.9, 0.1, 12)]);
    return o;
  },
  elevator({ w = 1.0 }) {
    return [['stainless', box(w, 2.15, 0.03, 0, 0, 0)], ['metal_black', box(0.004, 2.15, 0.032, 0, 0, 0)], ['stainless', box(w + 0.24, 2.4, 0.02, 0, 0, -0.02)], ['led', box(0.06, 0.14, 0.035, w / 2 + 0.2, 1.05, 0)]];
  },
  desk({ w = 1.2 }) {
    return [['lacquer_wood', box(w, 0.04, 0.6, 0, 0.73, 0)], ['metal_black', box(0.04, 0.73, 0.55, -w / 2 + 0.04, 0, 0)], ['metal_black', box(0.04, 0.73, 0.55, w / 2 - 0.04, 0, 0)],
      ['brass', cyl(0.07, 0.09, 0.04, w * 0.3, 0.77, -0.15)], ['brass', cyl(0.01, 0.01, 0.4, w * 0.3, 0.8, -0.15, 6)], ['lampshade', cyl(0.07, 0.12, 0.14, w * 0.3, 1.12, -0.12)],
      ...place(B.chair({}), 0, 0, 0.5, 0, -1)];
  },
  pendant({ h = 0.9, r = 0.25 }) { return [['metal_black', cyl(0.004, 0.004, h, 0, -h, 0, 6)], ['brass', cyl(r * 0.3, r, r * 0.8, 0, -h - r * 0.8, 0)], ['lamp', cyl(r * 0.9, r * 0.9, 0.01, 0, -h - r * 0.8, 0)]]; },
};

/** moves a list of [mat, geo] by (x, y, z) facing (fx, fz) */
function place(list, x, y, z, fx, fz) {
  const a = Math.atan2(fx, fz);
  for (const [, g] of list) { g.rotateY(a); g.translate(x, y, z); }
  return list;
}

/** builds every spec item; push(layer, level, mat, geo) collects them for merging */
export function buildItems(items, push) {
  rs = 7;
  for (const it of items) {
    const f = B[it.t]; if (!f) continue;
    const list = place(f(it), it.x, it.y, it.z, it.fx ?? 0, it.fz ?? 1);
    for (const [m, g] of list) push(it.layer || 'furniture', it.level, m, g);
  }
}

/** materials for the items (added to the building's material set) */
export function itemMaterials(M, P, extra) {
  return {
    upholstery: M({ name: 'Fabric_Upholstery_Taupe', color: 0xb9ab97, roughness: 0.96 }),
    cushion: M({ name: 'Fabric_Cushion_Ivory', color: 0xe6ddcf, roughness: 0.97 }),
    linen: M({ name: 'Linen_White', color: 0xf3f0ea, roughness: 0.95 }),
    throw: M({ name: 'Fabric_Throw_Sand', color: 0xc8a77e, roughness: 0.97 }),
    accent: M({ name: 'Fabric_Accent_Olive', color: 0x7d7a55, roughness: 0.96 }),
    lacquer_white: M({ name: 'Lacquer_White_Matte', color: 0xf1efea, roughness: 0.45 }),
    lacquer_wood: M({ name: 'Veneer_Oak_Light', map: extra.woodMap, color: 0xd8b48a, roughness: 0.5 }),
    wood_panel: M({ name: 'Wall_Panel_Oak_Fluted', map: extra.woodMap, color: 0xc9a274, roughness: 0.55 }),
    quartz: extra.quartz,
    ceramic: P({ name: 'Ceramic_White_Gloss', color: 0xfbfbf9, roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.05 }),
    basin_in: M({ name: 'Ceramic_Basin_Inner', color: 0xe9e9e6, roughness: 0.15 }),
    chrome: M({ name: 'Chrome', color: 0xe8e8e8, roughness: 0.06, metalness: 1 }),
    stainless: M({ name: 'Stainless_Brushed', color: 0xc9cbcc, roughness: 0.28, metalness: 1 }),
    brass: M({ name: 'Brass_Brushed', color: 0xc9a467, roughness: 0.3, metalness: 1 }),
    metal_black: M({ name: 'Metal_Black_Matte', color: 0x1e1e1f, roughness: 0.5, metalness: 0.6 }),
    mirror: M({ name: 'Mirror', color: 0xd9dcdc, roughness: 0.02, metalness: 1, envMapIntensity: 0.35 }),
    black_glass: M({ name: 'Glass_Black_Ceramic_Hob', color: 0x0c0c0d, roughness: 0.05, metalness: 0.2 }),
    tv: M({ name: 'TV_Screen', color: 0x050506, roughness: 0.08, metalness: 0.3 }),
    shower_glass: P({ name: 'Glass_Shower_Clear', color: 0xe8f1f2, roughness: 0.02, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide }),
    glass_vase: P({ name: 'Glass_Vase_Smoke', color: 0x8b8f86, roughness: 0.05, transparent: true, opacity: 0.5 }),
    curtain: M({ name: 'Curtain_Linen_Sheer', color: 0xf1ece2, roughness: 0.95, side: THREE.DoubleSide }),
    rug: M({ name: 'Rug_Wool', map: extra.rugMap, roughness: 1 }),
    pot: M({ name: 'Planter_Concrete', color: 0x9d968b, roughness: 0.9 }),
    soil: M({ name: 'Soil', color: 0x3b2f25, roughness: 1 }),
    carton: M({ name: 'Storage_Boxes', color: 0xb99b74, roughness: 0.9 }),
    lampshade: M({ name: 'Lamp_Shade_Linen', color: 0xf7ecd6, emissive: 0xffd9a0, emissiveIntensity: 0.6, roughness: 0.9 }),
    led: M({ name: 'LED_Strip_Warm', color: 0xffe6c0, emissive: 0xffd08a, emissiveIntensity: 2.5 }),
    fire: M({ name: 'Fire_Glow', color: 0xff8a2a, emissive: 0xff6a10, emissiveIntensity: 4 }),
    water_tub: P({ name: 'Water_Bath', color: 0xcfe6ea, roughness: 0.02, transparent: true, opacity: 0.5 }),
    wall_tiles: extra.wallTiles,
  };
}
