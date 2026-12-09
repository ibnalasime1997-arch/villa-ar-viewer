// Builds the villa from villa-spec.json (prisms extracted from the floor-plan PDF).
// Every mesh carries userData.layer and userData.level so the viewer can toggle
// layers. Units: metres, Y up, street (west) facade faces +Z.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildItems, itemMaterials } from './furniture.js';
// ---------- procedural PBR textures ----------
// Each material gets an albedo canvas plus a height canvas; a normal map is
// derived from the height (Sobel), so joints, pits and grooves catch the light.
let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
function canvas(size, w = size) { const c = document.createElement('canvas'); c.width = w; c.height = size; return c; }
function tex(c, meters, srgb = true) {
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = 8;
  t.userData.meters = meters;
  return t;
}
function normalFromHeight(hc, strength = 2) {
  const w = hc.width, h = hc.height;
  const src = hc.getContext('2d').getImageData(0, 0, w, h).data;
  const out = canvas(h, w); const g = out.getContext('2d'); const img = g.createImageData(w, h); const d = img.data;
  const H = (x, y) => src[(((y + h) % h) * w + ((x + w) % w)) * 4] / 255;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const dx = (H(x + 1, y - 1) + 2 * H(x + 1, y) + H(x + 1, y + 1)) - (H(x - 1, y - 1) + 2 * H(x - 1, y) + H(x - 1, y + 1));
    const dy = (H(x - 1, y + 1) + 2 * H(x, y + 1) + H(x + 1, y + 1)) - (H(x - 1, y - 1) + 2 * H(x, y - 1) + H(x + 1, y - 1));
    let nx = -dx * strength, ny = dy * strength, nz = 1; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l;
    const i = (y * w + x) * 4; d[i] = (nx * 0.5 + 0.5) * 255; d[i + 1] = (ny * 0.5 + 0.5) * 255; d[i + 2] = (nz * 0.5 + 0.5) * 255; d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0); return out;
}
function speckle(g, w, h, n, colorFn, rmax = 1.5) {
  for (let i = 0; i < n; i++) { g.fillStyle = colorFn(); g.beginPath(); g.arc(rnd() * w, rnd() * h, 0.4 + rnd() * rmax, 0, 7); g.fill(); }
}
const hsl = (h, s, l, a = 1) => `hsla(${h},${s}%,${l}%,${a})`;

// running-bond blocks: cols x rows per tile
function blocks(size, cols, rows, opt) {
  const A = canvas(size), Hc = canvas(size), a = A.getContext('2d'), hh = Hc.getContext('2d');
  const bw = size / cols, bh = size / rows;
  hh.fillStyle = '#808080'; hh.fillRect(0, 0, size, size);
  for (let r = 0; r < rows; r++) for (let c = -1; c <= cols; c++) {
    const x = c * bw + (r % 2 ? bw / 2 : 0), y = r * bh;
    const l = opt.l + (rnd() - 0.5) * opt.lv, hue = opt.h + (rnd() - 0.5) * 4;
    a.fillStyle = hsl(hue, opt.s, l); a.fillRect(x, y, bw, bh);
    hh.fillStyle = `rgb(${150 + rnd() * 30},0,0)`; hh.fillRect(x, y, bw, bh);
    if (opt.veins) for (let v = 0; v < opt.veins; v++) {            // travertine banding
      const vy = y + rnd() * bh; a.strokeStyle = hsl(hue - 4, opt.s + 8, l - 6 - rnd() * 6, 0.25 + rnd() * 0.3); a.lineWidth = 0.6 + rnd() * 2.2;
      a.beginPath(); a.moveTo(x, vy); for (let k = 1; k <= 6; k++) a.lineTo(x + (k * bw) / 6, vy + (rnd() - 0.5) * 3); a.stroke();
    }
  }
  if (opt.pits) {                                                  // travertine pores
    for (let i = 0; i < opt.pits; i++) {
      const x = rnd() * size, y = rnd() * size, rx = 0.6 + rnd() * 3, ry = 0.4 + rnd() * 1.2;
      a.fillStyle = hsl(opt.h - 3, opt.s + 6, opt.l - 18, 0.55); a.beginPath(); a.ellipse(x, y, rx, ry, 0, 0, 7); a.fill();
      hh.fillStyle = 'rgb(70,0,0)'; hh.beginPath(); hh.ellipse(x, y, rx, ry, 0, 0, 7); hh.fill();
    }
  }
  speckle(a, size, size, size * 6, () => hsl(opt.h, opt.s, opt.l + (rnd() - 0.5) * 14, 0.18), 0.9);
  // joints
  a.strokeStyle = opt.joint; hh.strokeStyle = '#141414'; a.lineWidth = hh.lineWidth = opt.jw;
  for (let r = 0; r <= rows; r++) { const y = r * bh; for (const g of [a, hh]) { g.beginPath(); g.moveTo(0, y); g.lineTo(size, y); g.stroke(); } }
  for (let r = 0; r < rows; r++) for (let c = 0; c <= cols; c++) {
    const x = c * bw + (r % 2 ? bw / 2 : 0); for (const g of [a, hh]) { g.beginPath(); g.moveTo(x, r * bh); g.lineTo(x, (r + 1) * bh); g.stroke(); }
  }
  return { A, Hc };
}
function noiseTex(size, base, amp, n) {
  const A = canvas(size), a = A.getContext('2d'); a.fillStyle = base; a.fillRect(0, 0, size, size);
  speckle(a, size, size, n, () => (rnd() > 0.5 ? `rgba(255,255,255,${rnd() * amp})` : `rgba(0,0,0,${rnd() * amp})`), 1.2);
  return A;
}
function marble(size, tiles) {
  const A = canvas(size), Hc = canvas(size), a = A.getContext('2d'), hh = Hc.getContext('2d');
  const t = size / tiles; hh.fillStyle = '#909090'; hh.fillRect(0, 0, size, size);
  for (let i = 0; i < tiles; i++) for (let j = 0; j < tiles; j++) {
    const l = 90 + (rnd() - 0.5) * 3; a.fillStyle = hsl(38, 22, l); a.fillRect(i * t, j * t, t, t);
    a.save(); a.beginPath(); a.rect(i * t, j * t, t, t); a.clip();
    for (let v = 0; v < 5; v++) {
      a.strokeStyle = hsl(30, 12, 62 + rnd() * 15, 0.18 + rnd() * 0.25); a.lineWidth = 0.6 + rnd() * 2; a.filter = 'blur(0.6px)';
      a.beginPath(); let x = i * t + rnd() * t, y = j * t; a.moveTo(x, y);
      for (let k = 0; k < 10; k++) { x += (rnd() - 0.35) * t * 0.25; y += t / 10; a.lineTo(x, y); } a.stroke();
    }
    a.restore(); a.filter = 'none';
  }
  a.strokeStyle = hsl(35, 10, 72); hh.strokeStyle = '#202020'; a.lineWidth = hh.lineWidth = 2;
  for (let k = 0; k <= tiles; k++) for (const g of [a, hh]) { g.beginPath(); g.moveTo(k * t, 0); g.lineTo(k * t, size); g.moveTo(0, k * t); g.lineTo(size, k * t); g.stroke(); }
  return { A, Hc };
}
// large-format polished porcelain 120 x 60 cm, warm ivory with soft calacatta-like veins
function carrara(size) {   // white marble with soft grey veins (stairs, worktops)
  const A = canvas(size), Hc = canvas(size), a = A.getContext('2d'), hh = Hc.getContext('2d');
  a.fillStyle = hsl(40, 8, 95); a.fillRect(0, 0, size, size); hh.fillStyle = '#909090'; hh.fillRect(0, 0, size, size);
  for (let v = 0; v < 26; v++) {
    a.strokeStyle = hsl(210, 4, 55 + rnd() * 25, 0.12 + rnd() * 0.3); a.lineWidth = 0.5 + rnd() * 2.2; a.filter = `blur(${(0.4 + rnd() * 1.4).toFixed(1)}px)`;
    a.beginPath(); let x = rnd() * size, y = -10; a.moveTo(x, y);
    while (y < size + 10) { x += (rnd() - 0.5) * size * 0.08; y += size / 18; a.lineTo(x, y); } a.stroke();
  }
  a.filter = 'none';
  return { A, Hc };
}
function rugTex(size) {
  const c = canvas(size), g = c.getContext('2d');
  g.fillStyle = hsl(34, 18, 78); g.fillRect(0, 0, size, size);
  g.strokeStyle = hsl(30, 14, 52); g.lineWidth = size * 0.02; g.strokeRect(size * 0.06, size * 0.06, size * 0.88, size * 0.88);
  g.lineWidth = size * 0.006; g.strokeRect(size * 0.1, size * 0.1, size * 0.8, size * 0.8);
  for (let i = 0; i < 9000; i++) { g.fillStyle = hsl(30, 10, 60 + rnd() * 30, 0.08); g.fillRect(rnd() * size, rnd() * size, 2, 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
function porcelain(size) {
  const A = canvas(size), Hc = canvas(size), a = A.getContext('2d'), hh = Hc.getContext('2d');
  const cols = 2, rows = 4, tw = size / cols, th = size / rows;   // tile covers 2.4 m -> 1.2 x 0.6 slabs
  hh.fillStyle = '#909090'; hh.fillRect(0, 0, size, size);
  for (let r = 0; r < rows; r++) for (let c = -1; c <= cols; c++) {
    const x = c * tw + (r % 2 ? tw / 2 : 0), y = r * th;
    const g = a.createLinearGradient(x, y, x + tw, y + th);
    const l = 91 + (rnd() - 0.5) * 2;
    g.addColorStop(0, hsl(40, 18, l)); g.addColorStop(1, hsl(36, 14, l - 2));
    a.fillStyle = g; a.fillRect(x, y, tw, th);
    a.save(); a.beginPath(); a.rect(x, y, tw, th); a.clip();
    for (let v = 0; v < 4; v++) {
      a.strokeStyle = hsl(30, 10, 60 + rnd() * 18, 0.12 + rnd() * 0.22); a.lineWidth = 0.5 + rnd() * 2.2; a.filter = 'blur(0.8px)';
      a.beginPath(); let px = x + rnd() * tw, py = y; a.moveTo(px, py);
      for (let k = 0; k < 12; k++) { px += (rnd() - 0.3) * tw * 0.18; py += th / 12 + (rnd() - 0.5) * 4; a.lineTo(px, py); } a.stroke();
    }
    a.restore(); a.filter = 'none';
  }
  a.strokeStyle = hsl(36, 8, 80); hh.strokeStyle = '#303030'; a.lineWidth = hh.lineWidth = 1.2;
  for (let r = 0; r <= rows; r++) for (const g of [a, hh]) { g.beginPath(); g.moveTo(0, r * th); g.lineTo(size, r * th); g.stroke(); }
  for (let r = 0; r < rows; r++) for (let c = 0; c <= cols; c++) { const x = c * tw + (r % 2 ? tw / 2 : 0); for (const g of [a, hh]) { g.beginPath(); g.moveTo(x, r * th); g.lineTo(x, (r + 1) * th); g.stroke(); } }
  return { A, Hc };
}
function slats(size) {
  const A = canvas(size), Hc = canvas(size), a = A.getContext('2d'), hh = Hc.getContext('2d');
  const n = 16, sh = size / n;
  for (let i = 0; i < n; i++) {
    const y = i * sh; a.fillStyle = hsl(28, 45, 40 + (rnd() - 0.5) * 6); a.fillRect(0, y, size, sh);
    for (let k = 0; k < 30; k++) { a.strokeStyle = hsl(25, 50, 25 + rnd() * 10, 0.2); a.lineWidth = 0.5 + rnd(); const yy = y + rnd() * sh; a.beginPath(); a.moveTo(0, yy); a.lineTo(size, yy + (rnd() - 0.5) * 2); a.stroke(); }
    const gr = hh.createLinearGradient(0, y, 0, y + sh); gr.addColorStop(0, '#303030'); gr.addColorStop(0.15, '#c0c0c0'); gr.addColorStop(0.85, '#b0b0b0'); gr.addColorStop(1, '#303030');
    hh.fillStyle = gr; hh.fillRect(0, y, size, sh);
    a.fillStyle = 'rgba(20,10,0,0.5)'; a.fillRect(0, y, size, 1.5);
  }
  return { A, Hc };
}
function asphalt(size) {
  const A = noiseTex(size, '#3b3b3d', 0.25, size * 40); const Hc = noiseTex(size, '#808080', 0.5, size * 40); return { A, Hc };
}

function loadTex(url, meters, srgb = true) {
  const t = new THREE.TextureLoader().load(url);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8;
  t.userData.meters = meters; return t;
}
const BASE = (typeof window !== 'undefined' && window.ASSET_BASE) || '';

export function makeMaterials() {
  seed = 7;
  const pbr = (name, { A, Hc }, meters, o = {}, nStrength = 2) => {
    const m = new THREE.MeshStandardMaterial({ name, map: tex(A, meters), normalMap: tex(normalFromHeight(Hc, nStrength), meters, false), ...o });
    m.normalScale.set(1, 1); return m;
  };
  const trav = blocks(1024, 2, 4, { h: 40, s: 30, l: 84, lv: 4, veins: 9, pits: 900, joint: 'hsl(38,20%,76%)', jw: 1.6 });
  const pav = blocks(512, 4, 8, { h: 36, s: 14, l: 74, lv: 8, joint: 'hsl(36,10%,55%)', jw: 2 });
  const side = blocks(512, 3, 6, { h: 30, s: 4, l: 56, lv: 8, joint: 'hsl(30,4%,35%)', jw: 2 });
  const roofT = blocks(512, 3, 3, { h: 35, s: 8, l: 78, lv: 5, joint: 'hsl(35,6%,60%)', jw: 2 });
  const stair = blocks(512, 1, 2, { h: 38, s: 18, l: 86, lv: 3, veins: 4, pits: 120, joint: 'hsl(38,12%,74%)', jw: 1 });
  const plasterH = noiseTex(512, '#808080', 0.35, 30000);
  const asph = asphalt(512);
  const woodF = loadTex(`${BASE}textures/wood_floor_color.jpg`, 2.0);
  const woodR = loadTex(`${BASE}textures/wood_floor_rough.jpg`, 2.0, false);
  const woodB = loadTex(`${BASE}textures/wood_floor_bump.jpg`, 2.0, false);
  const grass = loadTex(`${BASE}textures/grass.jpg`, 3);
  const waterN = loadTex(`${BASE}textures/water_normal.jpg`, 2, false);
  const M = (o) => new THREE.MeshStandardMaterial(o);
  const plasterN = tex(normalFromHeight(plasterH, 1.2), 1.0, false);
  const mats = {
    stone_ext: pbr('Travertine_Cladding_Cream', trav, 2.4, { roughness: 0.72 }, 3),
    plaster_ext: M({ name: 'Plaster_Exterior_Cream', color: 0xeadfca, roughness: 0.9, normalMap: plasterN }),
    plaster_int: M({ name: 'Paint_Interior_Off_White', color: 0xf4f0e8, roughness: 0.85, normalMap: plasterN }),
    stone: pbr('Marble_Stair_White_Carrara', carrara(1024), 1.4, { roughness: 0.12, envMapIntensity: 1.1 }, 0.6),
    concrete: M({ name: 'Concrete', color: 0xb9b5ad, roughness: 0.85, normalMap: plasterN }),
    tiles: pbr('Porcelain_Polished_120x60', porcelain(1024), 2.4, { roughness: 0.07, metalness: 0, envMapIntensity: 1.2 }, 1.2),
    wood: M({ name: 'Wood_Oak_Parquet', map: woodF, roughnessMap: woodR, bumpMap: woodB, bumpScale: 0.6, roughness: 0.9 }),
    wood_slats: pbr('Garage_Door_Wood_Slats', slats(512), 1.6, { roughness: 0.5 }, 3),
    steel_dark: M({ name: 'Steel_Door_Dark', color: 0x34322f, roughness: 0.4, metalness: 0.7 }),
    glass: new THREE.MeshPhysicalMaterial({ name: 'Glass_Bronze', color: 0x8d8778, metalness: 0, roughness: 0.02, transparent: true, opacity: 0.32, ior: 1.5, specularIntensity: 1, envMapIntensity: 2.2, depthWrite: false, side: THREE.DoubleSide }),
    alu: M({ name: 'Aluminium_Black_Anodized', color: 0x18181a, roughness: 0.32, metalness: 0.85 }),
    grass: M({ name: 'Grass', map: grass, roughness: 0.95 }),
    paving: pbr('Paving_Interlock_Light', pav, 1.2, { roughness: 0.85 }, 3),
    paving_dark: pbr('Paving_Sidewalk', side, 1.2, { roughness: 0.9 }, 3),
    asphalt: pbr('Asphalt', asph, 3, { roughness: 0.92 }, 1.5),
    road_line: M({ name: 'Road_Marking_White', color: 0xf2f2f0, roughness: 0.6 }),
    roof_tiles: pbr('Roof_Terrace_Tiles', roofT, 1.2, { roughness: 0.8 }, 2.5),
    water: new THREE.MeshPhysicalMaterial({ name: 'Water', color: 0x1e8fb8, roughness: 0.03, metalness: 0, normalMap: waterN, transparent: true, opacity: 0.88, envMapIntensity: 1.5 }),
    leaf: M({ name: 'Palm_Leaf', color: 0x4f7a2e, roughness: 0.75, side: THREE.DoubleSide }),
    trunk: M({ name: 'Palm_Trunk', color: 0x7a5d40, roughness: 1 }),
    fabric: M({ name: 'Fabric_Sofa_Beige', color: 0xcbbfa8, roughness: 0.95 }),
    fabric_dark: M({ name: 'Fabric_Charcoal', color: 0x45484d, roughness: 0.95 }),
    furn_wood: M({ name: 'Furniture_Walnut', map: woodF, color: 0x9a7a5a, roughness: 0.55 }),
    lamp: M({ name: 'Light_Fixture_Warm', color: 0xfff2d6, emissive: 0xffd9a0, emissiveIntensity: 2.2, roughness: 0.5 }),
    trim: M({ name: 'Facade_Frame_Cream', color: 0xf2e9d8, roughness: 0.8, normalMap: plasterN }),
    vent: M({ name: 'Facade_Vent_Dark', color: 0x2a2724, roughness: 0.8 }),
    gypsum: M({ name: 'Gypsum_Ceiling_White', color: 0xf7f5f1, roughness: 0.95 }),
    cove: M({ name: 'Cove_LED_Warm', color: 0xffe7c2, emissive: 0xffcf8a, emissiveIntensity: 3.0, roughness: 0.6 }),
  };
  const P = (o) => new THREE.MeshPhysicalMaterial(o);
  const wt = porcelain(1024);
  Object.assign(mats, itemMaterials(M, P, {
    woodMap: woodF,
    quartz: pbr('Quartz_Worktop_White', carrara(1024), 1.6, { roughness: 0.1 }, 0.4),
    wallTiles: pbr('Porcelain_Wall_Tiles_Light', wt, 1.2, { roughness: 0.15, color: 0xf2efe9 }, 0.8),
    rugMap: rugTex(512),
  }));
  for (const m of Object.values(mats)) {
    for (const k of ['map', 'normalMap', 'roughnessMap', 'bumpMap']) {
      const t = m[k]; if (!t || !t.userData.meters) continue;
      t.repeat.set(1 / t.userData.meters, 1 / t.userData.meters);
    }
  }
  woodF.repeat.set(1 / 2, 1); woodR.repeat.set(1 / 2, 1); woodB.repeat.set(1 / 2, 1);
  return mats;
}



// Extrudes a polygon (plan X/Z in metres) between y0 and y1.
function prism(p) {
  const shape = new THREE.Shape(p.outer.map(([x, z]) => new THREE.Vector2(x, -z)));
  for (const h of p.holes) shape.holes.push(new THREE.Path(h.map(([x, z]) => new THREE.Vector2(x, -z))));
  const g = new THREE.ExtrudeGeometry(shape, { depth: p.y1 - p.y0, bevelEnabled: false });
  g.rotateX(-Math.PI / 2);          // shape plane -> ground plane, extrusion -> +Y
  g.translate(0, p.y0, 0);
  return g;
}

function palm(x, z, h) {
  const geos = [];
  const tr = new THREE.CylinderGeometry(0.13, 0.22, h, 8); tr.translate(x, h / 2, z); geos.push(['trunk', tr]);
  for (let i = 0; i < 9; i++) {
    const leaf = new THREE.PlaneGeometry(2.4, 0.45, 4, 1);
    const pos = leaf.attributes.position;
    for (let k = 0; k < pos.count; k++) { const u = pos.getX(k) + 1.2; pos.setZ(k, -0.12 * u * u); }  // droop
    leaf.translate(1.2, 0, 0);
    leaf.rotateX(-Math.PI / 2);
    leaf.rotateZ(0.25);
    leaf.rotateY((i / 9) * Math.PI * 2 + Math.random() * 0.3);
    leaf.translate(x, h, z);
    geos.push(['leaf', leaf]);
  }
  return geos;
}

export function buildVillaFromSpec(spec) {
  const mats = makeMaterials();
  const groups = new Map();
  const push = (layer, level, mat, geo) => {
    const k = `${layer}|${level}|${mat}`;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(geo.index ? geo.toNonIndexed() : geo);
  };
  for (const p of spec.prisms) push(p.layer, p.level, p.mat, prism(p));
  // triangle vents: small dark triangular recesses on the facades
  for (const [x, y, z, nx, nz] of spec.vents || []) {
    const sh = new THREE.Shape([new THREE.Vector2(-0.15, 0), new THREE.Vector2(0.15, 0), new THREE.Vector2(0, 0.3)]);
    const g = new THREE.ExtrudeGeometry(sh, { depth: 0.04, bevelEnabled: false });
    g.rotateY(Math.atan2(nx, nz)); g.translate(x, y, z);
    push('walls_ext', 2, 'vent', g);
  }
  // wall sconces with a warm glow
  for (const [x, y, z, nx, nz] of spec.sconces || []) {
    const b = new THREE.BoxGeometry(0.12, 0.28, 0.1); b.rotateY(Math.atan2(nx, nz)); b.translate(x + nx * 0.05, y, z + nz * 0.05);
    push('site', -1, 'steel_dark', b);
    const l = new THREE.BoxGeometry(0.08, 0.02, 0.06); l.rotateY(Math.atan2(nx, nz)); l.translate(x + nx * 0.05, y - 0.15, z + nz * 0.05);
    push('site', -1, 'lamp', l);
  }
  for (const [x, z] of spec.trees) for (const [m, g] of palm(x, z, 4.5 + Math.random() * 2)) push('site', -1, m, g);
  // interior items keep their own (smooth) normals: separate merge groups
  buildItems(spec.items || [], (layer, level, mat, geo) => push(layer, level, `${mat}~`, geo));

  const root = new THREE.Group();
  root.name = 'Villa_G+2';
  const layerGroups = {};
  for (const [k, geos] of groups) {
    const [layer, level, key] = k.split('|');
    const smooth = key.endsWith('~'), matKey = smooth ? key.slice(0, -1) : key;
    geos.forEach((g) => { for (const a of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(a)) g.deleteAttribute(a); });
    const merged = mergeGeometries(geos, false);
    if (!smooth) merged.computeVertexNormals();
    if (!mats[matKey]) { console.warn('missing material', matKey); continue; }
    const mesh = new THREE.Mesh(merged, mats[matKey]);
    mesh.name = `${layer}_L${level}_${mats[matKey].name}`;
    mesh.userData = { layer, level: +level };
    mesh.castShadow = !['glass', 'water', 'lamp', 'cove', 'led', 'shower_glass', 'curtain', 'rug', 'fire'].includes(matKey);
    mesh.receiveShadow = true;
    if (!layerGroups[layer]) { const g = new THREE.Group(); g.name = layer; g.userData = { layer }; layerGroups[layer] = g; root.add(g); }
    layerGroups[layer].add(mesh);
  }
  // interior lights (one warm light per furnished room); switched on by the viewer
  const lg = new THREE.Group(); lg.name = 'interior_lights'; lg.userData = { lights: true };
  for (const [x, y, z] of spec.lights || []) {
    const l = new THREE.PointLight(0xffd6a0, 30, 11, 2); l.position.set(x, y, z); l.castShadow = false; lg.add(l);
  }
  lg.visible = false;
  root.add(lg);
  root.userData.viewpoints = spec.viewpoints;
  root.userData.rooms = spec.rooms || [];
  root.userData.levels = spec.levels;
  root.userData.source = 'floor-plans-pdf';
  return root;
}
