// Builds the villa from villa-spec.json (prisms extracted from the floor-plan PDF).
// Every mesh carries userData.layer and userData.level so the viewer can toggle
// layers. Units: metres, Y up, street (west) facade faces +Z.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

// ---------- procedural textures ----------
function canvasTex(size, draw, repeatMeters) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  draw(c.getContext('2d'), size);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  t.userData.meters = repeatMeters; // one texture tile covers this many metres
  return t;
}
function noise(g, s, base, amp, n = 4000) {
  g.fillStyle = base; g.fillRect(0, 0, s, s);
  for (let i = 0; i < n; i++) {
    const v = (Math.random() - 0.5) * amp;
    g.fillStyle = v > 0 ? `rgba(255,255,255,${v})` : `rgba(0,0,0,${-v})`;
    g.fillRect(Math.random() * s, Math.random() * s, 2, 2);
  }
}
export function makeMaterials() {
  const stone = canvasTex(512, (g, s) => {
    noise(g, s, '#d8c6a4', 0.12);
    g.strokeStyle = 'rgba(90,70,40,0.35)'; g.lineWidth = 3;
    const rows = 4;
    for (let r = 0; r < rows; r++) {
      const y = (r * s) / rows;
      g.beginPath(); g.moveTo(0, y); g.lineTo(s, y); g.stroke();
      const off = r % 2 ? s / 4 : 0;
      for (let x = off; x < s + 1; x += s / 2) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + s / rows); g.stroke(); }
    }
  }, 1.2);
  const tiles = canvasTex(512, (g, s) => {
    noise(g, s, '#e9e4da', 0.06, 2500);
    g.strokeStyle = 'rgba(120,110,95,0.35)'; g.lineWidth = 2;
    for (let i = 0; i <= 2; i++) { const p = (i * s) / 2; g.beginPath(); g.moveTo(p, 0); g.lineTo(p, s); g.moveTo(0, p); g.lineTo(s, p); g.stroke(); }
  }, 1.2);
  const wood = canvasTex(512, (g, s) => {
    g.fillStyle = '#8b5a36'; g.fillRect(0, 0, s, s);
    for (let i = 0; i < 160; i++) {
      g.strokeStyle = `rgba(${40 + Math.random() * 40},${20 + Math.random() * 20},10,${0.15 + Math.random() * 0.2})`;
      g.lineWidth = 1 + Math.random() * 2; const y = Math.random() * s;
      g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(s / 3, y + 6, (2 * s) / 3, y - 6, s, y); g.stroke();
    }
  }, 1.5);
  const grass = canvasTex(256, (g, s) => noise(g, s, '#5e8a3c', 0.25, 6000), 2);
  const paving = canvasTex(256, (g, s) => {
    noise(g, s, '#bdb5a6', 0.1, 1500);
    g.strokeStyle = 'rgba(80,75,65,0.4)'; g.lineWidth = 2; g.strokeRect(1, 1, s - 2, s - 2);
  }, 0.6);

  const darkPave = canvasTex(256, (g, s) => {
    noise(g, s, '#8f8a80', 0.12, 1500);
    g.strokeStyle = 'rgba(40,38,34,0.45)'; g.lineWidth = 2;
    for (let i = 0; i < 4; i++) { g.strokeRect(i * 64 + 1, 1, 62, 126); g.strokeRect(1, 129 + i * 0, 126, 62); }
  }, 0.8);
  const roofTiles = canvasTex(256, (g, s) => {
    noise(g, s, '#c9c3b8', 0.08, 1500);
    g.strokeStyle = 'rgba(90,85,75,0.35)'; g.lineWidth = 2;
    for (let i = 0; i <= 4; i++) { const p = (i * s) / 4; g.beginPath(); g.moveTo(p, 0); g.lineTo(p, s); g.moveTo(0, p); g.lineTo(s, p); g.stroke(); }
  }, 1.2);
  // cream travertine cladding as in the perspectives: large 1.2 x 0.6 m blocks
  const travertine = canvasTex(512, (g, s) => {
    noise(g, s, '#e8dcc4', 0.07, 5000);
    for (let i = 0; i < 70; i++) { g.strokeStyle = `rgba(160,135,95,${0.05 + Math.random() * 0.08})`; g.lineWidth = 1; const y = Math.random() * s; g.beginPath(); g.moveTo(0, y); g.lineTo(s, y + (Math.random() - 0.5) * 8); g.stroke(); }
    g.strokeStyle = 'rgba(120,100,70,0.28)'; g.lineWidth = 2;
    for (let r = 0; r < 4; r++) { const y = (r * s) / 4; g.beginPath(); g.moveTo(0, y); g.lineTo(s, y); g.stroke();
      const off = r % 2 ? s / 4 : 0; for (let x = off; x <= s; x += s / 2) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + s / 4); g.stroke(); } }
  }, 2.4);
  const slats = canvasTex(256, (g, s) => {
    g.fillStyle = '#a8794a'; g.fillRect(0, 0, s, s);
    for (let i = 0; i < 16; i++) { const y = (i * s) / 16; g.fillStyle = i % 2 ? 'rgba(0,0,0,0.08)' : 'rgba(255,255,255,0.06)'; g.fillRect(0, y, s, s / 16); g.fillStyle = 'rgba(40,25,10,0.45)'; g.fillRect(0, y, s, 2); }
    for (let i = 0; i < 90; i++) { g.strokeStyle = `rgba(60,35,15,${0.08 + Math.random() * 0.1})`; const y = Math.random() * s; g.beginPath(); g.moveTo(0, y); g.lineTo(s, y + 2); g.stroke(); }
  }, 1.6);
  const M = (o) => new THREE.MeshStandardMaterial(o);
  const mats = {
    stone_ext: M({ name: 'Travertine_Cladding_Cream', map: travertine, roughness: 0.78 }),
    wood_slats: M({ name: 'Garage_Door_Wood_Slats', map: slats, roughness: 0.55 }),
    steel_dark: M({ name: 'Steel_Door_Dark', color: 0x3b3a38, roughness: 0.45, metalness: 0.6 }),
    plaster_ext: M({ name: 'Plaster_Exterior_Cream', color: 0xeadfca, roughness: 0.88 }),
    plaster_int: M({ name: 'Plaster_Interior_White', color: 0xf4f1ec, roughness: 0.92 }),
    stone: M({ name: 'Stone_Travertine', map: stone, roughness: 0.8 }),
    concrete: M({ name: 'Concrete_Slab', color: 0xb9b5ad, roughness: 0.85 }),
    tiles: M({ name: 'Floor_Marble_Tiles', map: tiles, roughness: 0.3 }),
    wood: M({ name: 'Wood_Oak', map: wood, roughness: 0.6 }),
    glass: new THREE.MeshPhysicalMaterial({ name: 'Glass_Bronze', color: 0xa8a090, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.3, depthWrite: false }),
    alu: M({ name: 'Aluminium_Black', color: 0x1c1c1e, roughness: 0.4, metalness: 0.7 }),
    grass: M({ name: 'Grass', map: grass, roughness: 1 }),
    paving: M({ name: 'Paving_Light', map: paving, roughness: 0.85 }),
    paving_dark: M({ name: 'Paving_Sidewalk', map: darkPave, roughness: 0.9 }),
    roof_tiles: M({ name: 'Roof_Terrace_Tiles', map: roofTiles, roughness: 0.8 }),
    water: new THREE.MeshPhysicalMaterial({ name: 'Water', color: 0x2f9cc4, roughness: 0.05, transparent: true, opacity: 0.85 }),
    leaf: M({ name: 'Palm_Leaf', color: 0x4a7a32, roughness: 0.9, side: THREE.DoubleSide }),
    trunk: M({ name: 'Palm_Trunk', color: 0x7a5a3a, roughness: 1 }),
  };
  for (const m of Object.values(mats)) if (m.map) { const k = 1 / m.map.userData.meters; m.map.repeat.set(k, k); }
  return mats;
}

// Box UVs in world metres so tiled textures keep real-world scale.
function worldUV(geo, meters) {
  const p = geo.attributes.position, n = geo.attributes.normal, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i));
    let u, v;
    if (ay > 0.5) { u = p.getX(i); v = p.getZ(i); }
    else if (ax > 0.5) { u = p.getZ(i); v = p.getY(i); }
    else { u = p.getX(i); v = p.getY(i); }
    uv.setXY(i, u / meters, v / meters);
  }
  uv.needsUpdate = true;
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
  for (const [x, z] of spec.trees) for (const [m, g] of palm(x, z, 4.5 + Math.random() * 2)) push('site', -1, m, g);

  const root = new THREE.Group();
  root.name = 'Villa_G+2';
  const layerGroups = {};
  for (const [k, geos] of groups) {
    const [layer, level, matKey] = k.split('|');
    geos.forEach((g) => { for (const a of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(a)) g.deleteAttribute(a); });
    const merged = mergeGeometries(geos, false);
    merged.computeVertexNormals();
    const mesh = new THREE.Mesh(merged, mats[matKey]);
    mesh.name = `${layer}_L${level}_${mats[matKey].name}`;
    mesh.userData = { layer, level: +level };
    mesh.castShadow = matKey !== 'glass' && matKey !== 'water';
    mesh.receiveShadow = true;
    if (!layerGroups[layer]) { const g = new THREE.Group(); g.name = layer; g.userData = { layer }; layerGroups[layer] = g; root.add(g); }
    layerGroups[layer].add(mesh);
  }
  root.userData.viewpoints = spec.viewpoints;
  root.userData.levels = spec.levels;
  root.userData.source = 'floor-plans-pdf';
  return root;
}
