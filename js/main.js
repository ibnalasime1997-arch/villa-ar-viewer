import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { USDLoader } from 'three/addons/loaders/USDLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { computeBoundsTree, disposeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { t, getLang, setLang, applyLang } from './i18n.js';
import { buildVillaFromSpec } from './villa-building.js';
import { Walk } from './walk.js';
import { Tour } from './tour.js';
import { PhotoRender } from './photo.js';
import { Pano360 } from './pano360.js';
import { ARSession, arSupported, scaleLabel } from './ar.js';
import { classifyLayer, LAYER_ORDER, LAYER_COLORS } from './layers.js';
import { openQuickLook, isIOS, quickLookSupported } from './quicklook.js';

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

// Public URL of the hosted app (used for the QR code when AR is opened on a desktop
// or inside a preview frame). Falls back to the current page.
const APP_URL = window.APP_URL || (window.self === window.top ? location.href.split('#')[0] : '');
const $ = (s) => document.querySelector(s);
const FRAMED = (() => { try { return window.self !== window.top; } catch { return true; } })();

// ---------- renderer / scene ----------
const stage = $('#stage');
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: false });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.8;
renderer.localClippingEnabled = false;
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const SKY = new THREE.Color(0xdfe5e8);
scene.background = SKY;
scene.fog = new THREE.Fog(SKY, 150, 600);
const pmrem = new THREE.PMREMGenerator(renderer);
const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environment = envTex;
scene.environmentIntensity = 0.55;
const MOBILE = /Android|iPhone|iPad|Mobi/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
// sky: procedural blue sky with cumulus and a tree line (tools/make_sky.py):
// a 4k image for the background, a 1k HDR (no sun disc; the sun is the directional light) for lighting
let skyTex = null, skyBg = null;
new HDRLoader().load(`${window.ASSET_BASE || ''}textures/sky_clouds_1k.hdr`, (t) => {
  t.mapping = THREE.EquirectangularReflectionMapping;
  skyTex = t;
  const env = pmrem.fromEquirectangular(t).texture;
  scene.environment = env; scene.environmentIntensity = 1.0;
  if (!ar && !skyBg) { scene.background = t; scene.fog = null; }
}, undefined, (e) => console.warn('sky', e));
new THREE.TextureLoader().load(`${window.ASSET_BASE || ''}textures/sky_clouds_4k.jpg`, (t) => {
  t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  skyBg = t;
  if (!ar) { scene.background = t; scene.backgroundIntensity = 1.0; scene.fog = null; }
});

const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.05, 2000);
camera.position.set(30, 25, 40);

const hemi = new THREE.HemisphereLight(0xeaf2ff, 0x8a7f70, 0.35);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff3e0, 2.6);
sun.castShadow = true;
sun.shadow.mapSize.set(MOBILE ? 2048 : 4096, MOBILE ? 2048 : 4096);
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.03;
sun.shadow.radius = 3;
scene.add(sun, sun.target);

const placement = new THREE.Group(); placement.name = 'placement';
const content = new THREE.Group(); content.name = 'content';
placement.add(content);
scene.add(placement);

const groundMat3D = new THREE.MeshStandardMaterial({ color: 0xd6dccb, roughness: 1 });
{ // lawn around the plot, as in the perspectives
  const gt = new THREE.TextureLoader().load(`${window.ASSET_BASE || ''}textures/grass.jpg`);
  gt.wrapS = gt.wrapT = THREE.RepeatWrapping; gt.colorSpace = THREE.SRGBColorSpace; gt.anisotropy = 8; gt.repeat.set(140, 140);
  groundMat3D.map = gt;
}
const groundMatAR = new THREE.ShadowMaterial({ opacity: 0.35 });
// ground fades out at its edge so it blends into the sky image
{
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  const gr = g.createRadialGradient(128, 128, 40, 128, 128, 128); gr.addColorStop(0, '#fff'); gr.addColorStop(0.55, '#fff'); gr.addColorStop(1, '#000');
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
  groundMat3D.alphaMap = new THREE.CanvasTexture(c); groundMat3D.transparent = true; groundMat3D.depthWrite = false;
}
const ground = new THREE.Mesh(new THREE.CircleGeometry(1, 64).rotateX(-Math.PI / 2), groundMat3D);
ground.renderOrder = -1;
ground.receiveShadow = true; ground.name = 'ground';
ground.position.y = -0.03;
placement.add(ground);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 1;

const clipPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6);

// ambient occlusion (GTAO) for contact shadows in corners; on by default on desktop
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const gtao = new GTAOPass(scene, camera, innerWidth, innerHeight);
gtao.blendIntensity = 0.9;
gtao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1, thickness: 1, scale: 1, samples: 16, distanceFallOff: 1 });
composer.addPass(gtao);
composer.addPass(new OutputPass());
let hq = !MOBILE;

// ---------- state ----------
const S = {
  model: null, mode: 'orbit', layers: new Map(), levelMax: Infinity, size: new THREE.Vector3(), radius: 10,
  unit: 1, unitMode: 'auto', cut: 1, hour: 15, north: 0, viewpoints: [], usdzUrl: null, name: '', isVilla: false,
};
window.app = { THREE, scene, camera, renderer, placement, content, S, controls };

// ---------- helpers ----------
const toastEl = $('#toast'); let toastT;
function toast(msg, ms = 2600) { toastEl.textContent = msg; toastEl.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove('show'), ms); }
function modal(nodes, cls = '') {
  const body = $('#modalBody'); body.replaceChildren(...nodes); $('#modal').hidden = false;
  $('#modal .card').classList.toggle('wide', cls === 'wide');
}
$('#modalClose').onclick = () => { $('#modal').hidden = true; $('#modalBody video')?.pause(); };
const p = (txt, cls) => { const e = document.createElement('p'); e.textContent = txt; if (cls) e.className = cls; return e; };
function setLoading(v, frac = 0) { $('#loading').classList.toggle('done', !v); $('#loadBar').style.width = `${Math.round(frac * 100)}%`; }

// ---------- sun ----------
// Simple solar position for Riyadh latitude (24.7°N) at the equinox.
function sunDirection(hour, northDeg) {
  const phi = THREE.MathUtils.degToRad(24.7), dec = 0, H = THREE.MathUtils.degToRad((hour - 12) * 15);
  const el = Math.asin(Math.sin(phi) * Math.sin(dec) + Math.cos(phi) * Math.cos(dec) * Math.cos(H));
  const A = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(phi) - Math.tan(dec) * Math.cos(phi)); // from south, west +
  const az = A + Math.PI; // from north, clockwise (east = +90°)
  // model north vector: (0,0,-1) rotated by northDeg about +Y; east = north rotated -90°
  const n = THREE.MathUtils.degToRad(northDeg);
  const N = new THREE.Vector3(-Math.sin(n), 0, -Math.cos(n));
  const E = new THREE.Vector3(-Math.sin(n - Math.PI / 2), 0, -Math.cos(n - Math.PI / 2));
  const horiz = N.multiplyScalar(Math.cos(az)).add(E.multiplyScalar(Math.sin(az)));
  return horiz.multiplyScalar(Math.cos(Math.max(el, 0.05))).add(new THREE.Vector3(0, Math.sin(Math.max(el, 0.05)), 0)).normalize();
}
const _c = new THREE.Vector3();
function updateSun() {
  const dir = sunDirection(S.hour, S.north).applyEuler(new THREE.Euler(0, placement.rotation.y, 0));
  const s = placement.scale.x, R = Math.max(S.radius * s, 0.5);
  _c.set(0, S.size.y * 0.4, 0).multiplyScalar(s).add(placement.position);
  sun.position.copy(_c).addScaledVector(dir, R * 2.5);
  sun.target.position.copy(_c);
  const cam = sun.shadow.camera;
  cam.left = cam.bottom = -R * 1.15; cam.right = cam.top = R * 1.15; cam.near = R * 0.2; cam.far = R * 5;
  cam.updateProjectionMatrix();
  const h = S.hour; const low = Math.max(0, 1 - Math.abs(h - 12) / 6.5);
  sun.intensity = 0.8 + 2.8 * Math.min(1, low * 1.6);
  sun.color.setHSL(0.09, 0.6 * (1 - low) + 0.2, 0.75 + 0.15 * low);
}
function updateClip() {
  if (S.cut >= 0.999) { renderer.clippingPlanes = []; $('#cutOut').textContent = t('sectionOff'); return; }
  const local = S.cut * S.size.y;
  clipPlane.constant = placement.position.y + local * placement.scale.y;
  renderer.clippingPlanes = [clipPlane];
  $('#cutOut').textContent = `${local.toFixed(2)} ${t('meters')}`;
}

// ---------- model management ----------
function collectMeshes(root) { const out = []; root.traverse((o) => { if (o.isMesh) out.push(o); }); return out; }
function colliders() { return collectMeshes(content).filter((m) => m.visible && isShown(m) && m.material && !(m.material.transparent && m.material.opacity < 0.05)); }
function isShown(o) { while (o && o !== content) { if (!o.visible) return false; o = o.parent; } return true; }

function setModel(root, { name, isVilla = false, usdzUrl = null } = {}) {
  if (S.model) {
    content.remove(S.model);
    collectMeshes(S.model).forEach((m) => { m.geometry.disposeBoundsTree?.(); m.geometry.dispose(); });
  }
  if (S.usdzUrl && S.usdzUrl !== usdzUrl) URL.revokeObjectURL(S.usdzUrl);
  S.model = root; S.name = name; S.isVilla = isVilla; S.usdzUrl = usdzUrl;
  content.add(root);
  let tris = 0;
  collectMeshes(root).forEach((m) => {
    m.castShadow = true; m.receiveShadow = true;
    if (m.material?.transparent) m.castShadow = false;
    if (m.geometry.index || m.geometry.attributes.position) {
      tris += (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3;
      try { m.geometry.computeBoundsTree(); } catch { /* non-triangle geometry */ }
    }
  });
  S.tris = Math.round(tris);
  S.meshCount = collectMeshes(root).length;
  // units
  const raw = new THREE.Box3().setFromObject(root);
  const rawSize = raw.getSize(new THREE.Vector3());
  const maxd = Math.max(rawSize.x, rawSize.y, rawSize.z);
  S.unit = S.unitMode === 'auto' ? (maxd > 5000 ? 0.001 : maxd > 500 ? 0.01 : 1) : +S.unitMode;
  normalize();
  S.north = root.userData.northDeg ?? 0;
  $('#northRange').value = S.north; $('#northOut').textContent = `${S.north}°`;
  updateSun();   // north is known only now: re-aim the sun (it was lighting the wrong facades)
  S.viewpoints = (root.userData.viewpoints || []).map((v) => ({ id: v.id, pos: new THREE.Vector3(...v.pos), look: new THREE.Vector3(...v.look) }));
  setTimeout(buildRooms, 0);
  buildLayers();
  buildLevels();
  buildViewpoints();
  buildCutChips();
  S.cut = 1; $('#cutRange').value = 1;
  updateClip();
  frameOrbit();
  $('#modelName').textContent = name;
  $('#sourceNote').textContent = isVilla ? (getLang() === 'ar'
    ? 'مبني من ملفي المساقط والقطاعات: الجدران والفتحات بالمقاسات الفعلية، والارتفاعات من القطاعات وجداول الأبواب والنوافذ. التفاصيل الزخرفية للواجهات تقريبية.'
    : 'Built from the floor-plan and section PDFs: walls and openings at real dimensions, heights from the sections and door/window schedules. Facade ornament is approximate.') : '';
  updateFacts();
}
function normalize() {
  const root = S.model; if (!root) return;
  content.scale.setScalar(S.unit);
  content.position.set(0, 0, 0);
  content.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root);
  const c = box.getCenter(new THREE.Vector3());
  content.position.set(-c.x, -box.min.y, -c.z);
  content.updateMatrixWorld(true);
  const b2 = new THREE.Box3().setFromObject(root);
  b2.getSize(S.size);
  S.radius = S.size.length() / 2;
  ground.scale.setScalar(Math.max(S.size.x, S.size.z) * (ar ? 3 : 6));
  updateSun();
}
function updateFacts() {
  const f = (v) => v.toFixed(2);
  $('#dimsOut').textContent = `${f(S.size.x)} × ${f(S.size.z)} × ${f(S.size.y)} ${t('meters')}`;
  $('#statsOut').textContent = `${S.meshCount} ${t('meshes')} • ${S.tris.toLocaleString()} ${t('tris')}`;
}
function frameOrbit() {
  const r = S.radius;
  controls.target.set(0, S.size.y * 0.35, 0);
  const vf = THREE.MathUtils.degToRad(camera.fov), hf = 2 * Math.atan(Math.tan(vf / 2) * camera.aspect);
  const dist = (r / Math.sin(Math.min(vf, hf) / 2)) * 0.85;
  camera.position.set(0.5, 0.42, 0.75).normalize().multiplyScalar(dist);
  camera.near = Math.max(0.02, r / 2000); camera.far = r * 60; camera.updateProjectionMatrix();
  controls.maxDistance = r * 8;
  if (scene.fog) { scene.fog.near = r * 6; scene.fog.far = r * 20; }
  controls.update();
}

// ---------- layers & levels ----------
function buildLayers() {
  S.layers.clear();
  for (const m of collectMeshes(S.model)) {
    const key = classifyLayer(m, S.model);
    m.userData._layer = key;
    if (!S.layers.has(key)) S.layers.set(key, { key, meshes: [], on: true, color: LAYER_COLORS[key] || m.material?.color?.getHexString?.() || 'cccccc' });
    S.layers.get(key).meshes.push(m);
  }
  renderLayerList();
}
function layerLabel(key) {
  const k = `layer_${key}`; const s = t(k);
  return s === k ? key.replace(/^other:/, '') : s;
}
function renderLayerList() {
  const ul = $('#layerList'); ul.replaceChildren();
  const keys = [...S.layers.keys()].sort((a, b) => (LAYER_ORDER.indexOf(a) + 1 || 99) - (LAYER_ORDER.indexOf(b) + 1 || 99));
  for (const k of keys) {
    const L = S.layers.get(k);
    const li = document.createElement('li');
    const lab = document.createElement('label');
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = L.on; cb.dataset.layer = k;
    cb.onchange = () => { L.on = cb.checked; applyVisibility(); };
    const sw = document.createElement('span'); sw.className = 'sw'; sw.style.background = `#${L.color}`;
    const nm = document.createElement('span'); nm.textContent = layerLabel(k);
    const cnt = document.createElement('span'); cnt.className = 'cnt'; cnt.textContent = L.meshes.length;
    lab.append(cb, sw, nm); li.append(lab, cnt); ul.append(li);
  }
}
function applyVisibility() {
  for (const L of S.layers.values()) for (const m of L.meshes) {
    const lv = m.userData.level;
    m.visible = L.on && (typeof lv !== 'number' || lv < 0 || lv <= S.levelMax);
  }
}
function buildLevels() {
  const levels = new Set();
  collectMeshes(S.model).forEach((m) => { if (typeof m.userData.level === 'number' && m.userData.level >= 0) levels.add(m.userData.level); });
  const box = $('#levelChips'); box.replaceChildren();
  $('#levelBox').hidden = levels.size < 2;
  S.levelMax = Infinity;
  const names = [t('lvl0'), t('lvl1'), t('lvl2')];
  const opts = [[Infinity, t('level_all')], ...[0, 1, 2].filter((l) => levels.has(l)).map((l) => [l, `${t('lvl' + l)} ${getLang() === 'ar' ? 'وما تحته' : '& below'}`])];
  void names;
  for (const [v, label] of opts) {
    const b = document.createElement('button'); b.className = 'mini' + (v === Infinity ? ' on' : ''); b.textContent = label;
    b.onclick = () => { S.levelMax = v; box.querySelectorAll('.mini').forEach((x) => x.classList.toggle('on', x === b)); applyVisibility(); };
    box.append(b);
  }
}
$('#layersAll').onclick = () => { S.layers.forEach((L) => { L.on = true; }); renderLayerList(); applyVisibility(); };
$('#layersNone').onclick = () => { S.layers.forEach((L) => { L.on = false; }); renderLayerList(); applyVisibility(); };

// ---------- section ----------
function buildCutChips() {
  const box = $('#cutChips'); box.replaceChildren();
  const opts = [[1, t('sectionOff')]];
  if (S.isVilla) {
    const lv = S.model.userData.levels || [];
    lv.forEach((y, i) => opts.push([(y + 1.2) / S.size.y, `${t('lvl' + i)} (${getLang() === 'ar' ? 'مسقط' : 'plan'})`]));
  } else opts.push([0.33, '1/3'], [0.66, '2/3']);
  for (const [v, label] of opts) {
    const b = document.createElement('button'); b.className = 'mini'; b.textContent = label;
    b.onclick = () => { S.cut = Math.min(1, v); $('#cutRange').value = S.cut; updateClip(); };
    box.append(b);
  }
}
$('#cutRange').oninput = (e) => { S.cut = +e.target.value; updateClip(); };

// ---------- light controls ----------
const fmtHour = (h) => `${String(Math.floor(h)).padStart(2, '0')}:${String(Math.round((h % 1) * 60)).padStart(2, '0')}`;
$('#timeRange').oninput = (e) => { S.hour = +e.target.value; $('#timeOut').textContent = fmtHour(S.hour); updateSun(); };
$('#northRange').oninput = (e) => { S.north = +e.target.value; $('#northOut').textContent = `${S.north}°`; updateSun(); };
$('#expRange').oninput = (e) => { renderer.toneMappingExposure = +e.target.value; $('#expOut').textContent = (+e.target.value).toFixed(2); };
$('#shadowToggle').onchange = (e) => { sun.castShadow = e.target.checked; };
function setInteriorLights(on) {
  S.lightsOn = on; $('#lightsToggle').checked = on;
  S.model?.traverse((o) => { if (o.userData?.lights) o.visible = on; });
}
$('#lightsToggle').onchange = (e) => setInteriorLights(e.target.checked);
$('#hqToggle').checked = hq;
$('#hqToggle').onchange = (e) => { hq = e.target.checked; };
$('#unitSel').onchange = (e) => {
  S.unitMode = e.target.value;
  if (S.model) {
    const raw = new THREE.Box3().setFromObject(S.model); content.scale.setScalar(1);
    const sz = new THREE.Box3().setFromObject(S.model).getSize(new THREE.Vector3()); void raw;
    const maxd = Math.max(sz.x, sz.y, sz.z) / (content.scale.x || 1);
    S.unit = S.unitMode === 'auto' ? (maxd > 5000 ? 0.001 : maxd > 500 ? 0.01 : 1) : +S.unitMode;
    normalize(); updateFacts(); frameOrbit(); updateClip();
  }
};

// ---------- panel / tabs ----------
document.querySelectorAll('.tabs button').forEach((b) => {
  b.onclick = () => {
    document.querySelectorAll('.tabs button').forEach((x) => x.classList.toggle('on', x === b));
    document.querySelectorAll('.tab').forEach((s) => s.classList.toggle('on', s.id === `tab-${b.dataset.tab}`));
    $('#panel').classList.add('open');
  };
});
$('#panelGrip').onclick = () => $('#panel').classList.toggle('open');

// ---------- viewpoints & walk ----------
const walk = new Walk(camera, renderer.domElement, $('#joy'), colliders);
function vpLabel(id) { const k = `vp_${id}`; const s = t(k); return s === k ? id : s; }
function buildViewpoints() {
  const bar = $('#vpBar'); bar.replaceChildren();
  const vps = S.viewpoints.length ? S.viewpoints : [];
  for (const v of vps) {
    const b = document.createElement('button'); b.className = 'chip'; b.textContent = vpLabel(v.id);
    b.onclick = () => goViewpoint(v);
    bar.append(b);
  }
  if (S.mode === 'walk') { const o = document.createElement('button'); o.className = 'chip dark'; o.textContent = t('orbit'); o.onclick = () => setMode('orbit'); bar.append(o); }
}
function toWorld(v) { return S.model.localToWorld(v.clone()); }
// rooms read from the plans: one tap walks you into the room (then Render from there)
function buildRooms() {
  const box = $('#roomList'); box.replaceChildren();
  const rooms = S.model?.userData.rooms || [];
  $('[data-tab="rooms"]').hidden = !rooms.length;
  const names = { bath: t('rm_bath'), masterbath: t('rm_masterbath'), lift: t('rm_lift') };
  for (const L of [0, 1, 2]) {
    const rs = rooms.filter((r) => r.level === L); if (!rs.length) continue;
    const h = document.createElement('h4'); h.textContent = t(`lvl${L}`); box.append(h);
    const row = document.createElement('div'); row.className = 'row wrap gap';
    let n = 0;
    for (const r of rs) {
      const b = document.createElement('button'); b.className = 'chip';
      const nm = getLang() === 'ar' ? (r.ar || names[r.kind] || r.kind) : (t(`rmk_${r.kind}`) !== `rmk_${r.kind}` ? t(`rmk_${r.kind}`) : r.kind);
      b.textContent = (r.kind === 'bath') ? `${nm} ${++n}` : nm;
      b.onclick = () => { goViewpoint({ pos: new THREE.Vector3(...r.pos), look: new THREE.Vector3(...r.look) }); if (MOBILE) $('#panel').classList.remove('open'); };
      row.append(b);
    }
    box.append(row);
  }
}
function goViewpoint(v) {
  content.updateMatrixWorld(true);
  setMode('walk', { feet: toWorld(v.pos), look: toWorld(v.look) });
}
function defaultWalkStart() {
  if (S.viewpoints.length) { const v = S.viewpoints.find((x) => x.id === 'entrance') || S.viewpoints[0]; return { feet: toWorld(v.pos), look: toWorld(v.look) }; }
  return { feet: new THREE.Vector3(0, 0, S.size.z / 2 + 3), look: new THREE.Vector3(0, 1.6, 0) };
}

// ---------- guided tour (eye level, 1.5 m) ----------
const tour = new Tour(camera, colliders);
function tourUI() {
  const on = S.mode === 'tour';
  $('#tourUI').hidden = !on;
  $('#tourPlay').textContent = tour.playing ? '❚❚' : '▶';
}
function startTour() {
  if (!tour.ready) return;
  $('#modal').hidden = true;
  setMode('tour');
}
$('#tourPlay').onclick = () => { if (tour.t >= tour.duration) tour.reset(); tour.playing = !tour.playing; tourUI(); };
$('#tourStop').onclick = () => setMode('orbit');
// drag (finger or mouse) to look around 360 deg while the tour keeps walking; double tap re-centres
{
  const el = renderer.domElement; let drag = null, lastTap = 0;
  el.addEventListener('pointerdown', (e) => {
    if (S.mode !== 'tour') return;
    const now = performance.now(); if (now - lastTap < 300) { tour.lookYaw = 0; tour.lookPitch = 0; tour.look(0, 0); } lastTap = now;
    drag = { x: e.clientX, y: e.clientY, id: e.pointerId }; el.setPointerCapture?.(e.pointerId);
  });
  el.addEventListener('pointermove', (e) => {
    if (!drag || S.mode !== 'tour' || e.pointerId !== drag.id) return;
    const k = (camera.fov * Math.PI / 180) / el.clientHeight;
    tour.look((e.clientX - drag.x) * k, (e.clientY - drag.y) * k);
    drag.x = e.clientX; drag.y = e.clientY;
  });
  const up = () => { drag = null; };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
}
$('#tourSeek').oninput = (e) => { tour.yaw = null; tour.pose(+e.target.value / 1000 * tour.duration, 1); };
tour.onEnd = tourUI;
function flatVideo() {
  const v = document.createElement('video');
  v.src = 'media/tour.mp4'; v.controls = true; v.playsInline = true; v.autoplay = true; v.preload = 'auto';
  v.setAttribute('playsinline', ''); v.className = 'tourvid';
  const live = document.createElement('button'); live.className = 'chip'; live.textContent = t('tourLive'); live.onclick = startTour;
  v.onerror = () => { v.replaceWith(p(t('tourNoVideo'))); };
  modal([p(t('tourTitle')), v, live], 'wide');
}
// 360 tour: chapters listed in media/tour360.json; falls back to the flat video
const pano = new Pano360($('#pano360'), { t });
let panoChapters = null, panoCh = 0;
const fmtT = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
function panoOpen(i) {
  panoCh = i; const c = panoChapters[i];
  $('#panoTitle').textContent = t('panoTitle');
  $('#panoChapters').replaceChildren(...panoChapters.map((ch, k) => {
    const b = document.createElement('button'); b.className = `chip${k === i ? ' on' : ''}`; b.textContent = `${k + 1}. ${t(ch.key)}`; b.onclick = () => panoOpen(k); return b;
  }));
  pano.open(`media/${c.file}`);
}
pano.video.addEventListener('ended', () => { if (panoCh + 1 < panoChapters.length) panoOpen(panoCh + 1); });
pano.onTick = (v) => {
  if (v.duration) { $('#panoSeek').value = Math.round(v.currentTime / v.duration * 1000); $('#panoTime').textContent = `${fmtT(v.currentTime)} / ${fmtT(v.duration)}`; }
  $('#panoPlay').textContent = v.paused ? '▶' : '❚❚';
};
$('#panoPlay').onclick = () => { const v = pano.video; if (v.paused) v.play().catch(() => {}); else v.pause(); };
$('#panoSeek').oninput = (e) => { const v = pano.video; if (v.duration) v.currentTime = e.target.value / 1000 * v.duration; };
$('#panoClose').onclick = () => pano.close();
$('#panoGyro').onclick = async () => { const on = await pano.toggleGyro(); $('#panoGyro').classList.toggle('on', on); };
$('#panoFlat').onclick = () => { pano.close(); flatVideo(); };
$('#panoLive').onclick = () => { pano.close(); startTour(); };
$('#btnTour').onclick = async () => {
  if (!panoChapters) { try { panoChapters = (await (await fetch('media/tour360.json')).json()).chapters; } catch { panoChapters = []; } }
  if (panoChapters.length) panoOpen(0); else flatVideo();
};
window.app.pano = pano;

// ---------- photoreal render (path tracing) of the current view ----------
const photo = new PhotoRender(renderer, { mobile: MOBILE });
photo.sunLight = sun;
async function startRender() {
  if (renderer.xr.isPresenting || photo.active) return;
  tour.playing = false; tourUI();
  controls.enabled = false; walk.enabled = false;
  document.body.classList.add('rendering');
  $('#renderUI').hidden = false; $('#renderProg').textContent = t('renderPrep'); $('#renderBar').style.width = '0%';
  await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 30)));
  const lp = S.model ? S.model.worldToLocal(camera.position.clone()) : null;
  photo.interior = !!lp && S.isVilla && lp.x > 0.3 && lp.x < 21.7 && lp.z > 0.3 && lp.z < 32.3 && lp.y < 11.6;
  try { await photo.start(scene, camera, skyTex); }
  catch (e) { console.error(e); toast(String(e.message || e), 5000); stopRender(); }
}
function stopRender() {
  photo.stop();
  document.body.classList.remove('rendering');
  $('#renderUI').hidden = true;
  if (S.mode === 'orbit') controls.enabled = true;
  if (S.mode === 'walk') walk.enabled = true;
}
$('#btnRender').onclick = startRender;
$('#renderClose').onclick = stopRender;
$('#renderSave').onclick = () => {
  photo.step();
  const a = document.createElement('a'); a.href = photo.snapshot(); a.download = `villa-render-${Date.now()}.png`; a.click();
};
window.app.photo = photo; window.app.startRender = startRender; window.app.stopRender = stopRender;

// ---------- modes ----------
let ar = null;
async function setMode(mode, opts = {}) {
  if (mode === 'ar') return startAR();
  S.mode = mode;
  document.querySelectorAll('.dock button').forEach((b) => b.classList.toggle('on', b.dataset.mode === mode));
  $('#walkUI').hidden = mode !== 'walk';
  if (mode !== 'tour') { tour.playing = false; }
  tourUI();
  if (mode === 'tour') {
    walk.stop(); controls.enabled = false;
    camera.fov = 66; camera.near = 0.05; camera.far = Math.max(500, S.radius * 20); camera.updateProjectionMatrix();
    setInteriorLights(true);
    tour.reset(); tour.pose(0); tour.playing = true; tourUI(); toast(t('tourDrag'), 4000);
  } else if (mode === 'walk') {
    camera.fov = 50;
    document.activeElement?.blur?.();
    controls.enabled = false;
    content.updateMatrixWorld(true);
    const st = opts.feet ? opts : defaultWalkStart();
    camera.near = 0.05; camera.far = Math.max(500, S.radius * 20); camera.updateProjectionMatrix();
    walk.start(st.feet, st.look);
    setInteriorLights(true);
  } else {
    walk.stop(); camera.fov = 50; camera.updateProjectionMatrix();
    controls.enabled = true;
    frameOrbit();
  }
  buildViewpoints();
}
document.querySelectorAll('.dock button').forEach((b) => { b.onclick = () => setMode(b.dataset.mode); });

function showQR(msg) {
  const nodes = [p(msg)];
  if (!APP_URL) { modal(nodes); return; }
  try {
    const qr = window.qrcode(0, 'M'); qr.addData(APP_URL); qr.make();
    const img = new Image(); img.alt = 'QR'; img.src = qr.createDataURL(6, 8); nodes.push(img);
  } catch { /* QR library missing */ }
  nodes.push(p(APP_URL, 'url'));
  modal(nodes);
}

async function startAR() {
  if (isIOS()) {
    if (FRAMED || !quickLookSupported()) { showQR(t('arFramed')); return; }
    toast(t('iosPreparing'), 8000);
    try { await openQuickLook(content, S, arScaleOptions.find((o) => o.on)?.v ?? 1); toast(t('iosHint'), 6000); }
    catch (e) { console.error(e); toast(String(e.message || e)); }
    return;
  }
  if (!(await arSupported())) {
    const mobile = /Android|Mobi/i.test(navigator.userAgent);
    if (FRAMED) showQR(t('arFramed'));
    else if (mobile) modal([p(t('arUnsupported'))]);
    else showQR(t('arUnsupportedDesktop'));
    return;
  }
  ar = new ARSession({
    renderer, scene, camera, placement,
    onState: arState,
    onEnd: endAR,
  });
  ar.scale = arScaleOptions.find((o) => o.on)?.v ?? 1;
  try {
    document.body.classList.add('ar-mode');
    $('#arUI').hidden = false;
    scene.background = null; scene.fog = null;
    ground.material = groundMatAR;
    S.siteWasOn = S.layers.get('site')?.on;
    await ar.start($('#ui'));
    S.mode = 'ar';
  } catch (e) {
    console.error(e); toast(`AR: ${e.message || e}`, 5000); endAR();
  }
}
function endAR() {
  document.body.classList.remove('ar-mode');
  $('#arUI').hidden = true;
  scene.background = skyBg || skyTex || SKY; scene.fog = skyTex ? null : new THREE.Fog(SKY, S.radius * 6, S.radius * 20);
  ground.material = groundMat3D;
  placement.position.set(0, 0, 0); placement.rotation.set(0, 0, 0); placement.scale.setScalar(1); placement.visible = true;
  renderer.setAnimationLoop(loop);
  ar = null;
  setMode('orbit');
}
const arScaleOptions = [1, 1 / 20, 1 / 50, 1 / 100, 1 / 200].map((v, i) => ({ v, on: i === 0 }));
function renderARScale() {
  const box = $('#arScale'); box.replaceChildren();
  for (const o of arScaleOptions) {
    const b = document.createElement('button'); b.className = 'mini' + (o.on ? ' on' : ''); b.textContent = o.v === 1 ? t('realScale') : scaleLabel(o.v);
    b.onclick = () => { arScaleOptions.forEach((x) => { x.on = x === o; }); renderARScale(); ar?.setScale(o.v); };
    box.append(b);
  }
}
function arState(state) {
  const st = $('#arStatus');
  if (state === 'searching') st.textContent = t('arFindFloor');
  if (state === 'ready') st.textContent = t('arTapPlace');
  if (state === 'placed') st.textContent = `${t('arPlaced')} • ${scaleLabel(placement.scale.x)}`;
  $('#arPlace').hidden = state === 'placed';
  $('#arReposition').hidden = state !== 'placed';
  $('#arInside').hidden = state !== 'placed';
  updateClip();
}
$('#arPlace').addEventListener('beforexrselect', (e) => e.preventDefault());
$('#arUI').addEventListener('beforexrselect', (e) => e.preventDefault());
$('#panel').addEventListener('beforexrselect', (e) => e.preventDefault());
$('#arPlace').onclick = () => { if (!ar?.place()) toast(t('arFindFloor')); };
$('#arReposition').onclick = () => ar?.reposition();
$('#arExit').onclick = () => ar?.end();
$('#arLayers').onclick = () => $('#panel').classList.toggle('open');
$('#arInside').onclick = () => {
  const v = S.viewpoints.find((x) => x.id === 'hall' || x.id === 'living') || S.viewpoints.find((x) => x.id === 'entrance');
  content.updateMatrixWorld(true);
  // model-local point -> placement-local point
  const local = v ? placement.worldToLocal(S.model.localToWorld(v.pos.clone())) : new THREE.Vector3(0, 0, 0);
  arScaleOptions.forEach((x) => { x.on = x.v === 1; }); renderARScale();
  ar?.putInside(local);
};

// ---------- import ----------
const gltfLoader = new GLTFLoader();
const draco = new DRACOLoader().setDecoderPath(window.LIB_BASE ? `${window.LIB_BASE}libs/draco/gltf/` : 'vendor/three/addons/libs/draco/');
gltfLoader.setDRACOLoader(draco);
const ktx2 = new KTX2Loader().setTranscoderPath(window.LIB_BASE ? `${window.LIB_BASE}libs/basis/` : 'vendor/three/addons/libs/basis/').detectSupport(renderer);
gltfLoader.setKTX2Loader(ktx2);
gltfLoader.setMeshoptDecoder(MeshoptDecoder);

export async function importFiles(files) {
  files = [...files];
  const main = files.find((f) => /\.(glb|gltf)$/i.test(f.name)) || files.find((f) => /\.(usdz|usda|usdc|usd)$/i.test(f.name));
  if (!main) { toast(`${t('importError')} — ${t('importHelp')}`, 5000); return; }
  setLoading(true, 0.2);
  const urls = new Map(files.map((f) => [f.name, URL.createObjectURL(f)]));
  try {
    let root, usdzUrl = null;
    if (/\.(glb|gltf)$/i.test(main.name)) {
      const mgr = new THREE.LoadingManager();
      mgr.setURLModifier((u) => { const n = decodeURIComponent(u.split('/').pop().split('?')[0]); return urls.get(n) || u; });
      gltfLoader.manager = mgr;
      const g = await gltfLoader.loadAsync(urls.get(main.name), (e) => e.total && setLoading(true, 0.2 + 0.7 * e.loaded / e.total));
      root = g.scene;
    } else {
      const loader = new USDLoader();
      root = await new Promise((res, rej) => loader.load(urls.get(main.name), res, undefined, rej));
      if (/\.usdz$/i.test(main.name)) usdzUrl = urls.get(main.name);
    }
    root.name = main.name;
    setModel(root, { name: main.name, usdzUrl });
    if (S.mode !== 'orbit') setMode('orbit');
    toast(`${t('imported')}: ${main.name}`);
  } catch (e) {
    console.error(e); toast(`${t('importError')}: ${e.message || e}`, 5000);
  } finally {
    setLoading(false, 1);
    for (const [n, u] of urls) if (u !== S.usdzUrl) setTimeout(() => URL.revokeObjectURL(u), 3000), void n;
  }
}
$('#fileInput').onchange = (e) => { importFiles(e.target.files); e.target.value = ''; };
addEventListener('dragover', (e) => e.preventDefault());
addEventListener('drop', (e) => { e.preventDefault(); if (e.dataTransfer?.files?.length) importFiles(e.dataTransfer.files); });

async function loadVilla() {
  setLoading(true, 0.1);
  const res = await fetch('models/villa-spec.json');
  const spec = await res.json();
  setLoading(true, 0.5);
  const root = buildVillaFromSpec(spec);
  root.userData.northDeg = 90;   // plan: north is -X in model space
  setModel(root, { name: getLang() === 'ar' ? 'فيلا سكنية (أرضي + 2)' : 'Residential villa (G+2)', isVilla: true });
  setLoading(false, 1);
  try {
    const td = await (await fetch('models/tour.json')).json();
    content.updateMatrixWorld(true);
    tour.load(td, toWorld);
  } catch (e) { console.warn('tour', e); }
  $('#btnTour').hidden = !tour.ready;
}
$('#btnSample').onclick = () => loadVilla().then(() => setMode('orbit'));

// ---------- language ----------
$('#btnLang').onclick = () => {
  setLang(getLang() === 'ar' ? 'en' : 'ar');
  if (S.model) { renderLayerList(); buildLevels(); buildViewpoints(); buildRooms(); buildCutChips(); updateFacts(); updateClip(); renderARScale(); if (S.isVilla) $('#modelName').textContent = getLang() === 'ar' ? 'فيلا سكنية (أرضي + 2)' : 'Residential villa (G+2)'; }
};

// ---------- loop ----------
const timer = new THREE.Timer();
function loop(time, frame) {
  timer.update(time); const dt = timer.getDelta();
  if (ar && frame) ar.frame(frame);
  if (photo.active) {
    photo.step();
    $('#renderProg').textContent = photo.done ? `${t('renderDone')} · ${photo.samples} ${t('renderSamples')}` : `${Math.round(photo.progress * 100)}% · ${photo.samples} ${t('renderSamples')}`;
    $('#renderBar').style.width = `${photo.progress * 100}%`;
    return;
  }
  if (S.mode === 'walk') walk.update(dt);
  else if (S.mode === 'tour') { tour.update(dt); $('#tourSeek').value = Math.round(tour.t / tour.duration * 1000); }
  else if (S.mode === 'orbit') controls.update();
  if (ar) { updateSun(); updateClip(); }
  if (hq && !renderer.xr.isPresenting) composer.render(dt); else renderer.render(scene, camera);
}
renderer.setAnimationLoop(loop);
addEventListener('resize', () => {
  if (renderer.xr.isPresenting) return;
  camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight);
});

// ---------- boot ----------
applyLang();
renderARScale();
$('#timeOut').textContent = fmtHour(S.hour);
loadVilla().catch((e) => { console.error(e); toast(String(e)); setLoading(false); });
window.app.setMode = setMode; window.app.importFiles = importFiles; window.app.walk = walk; window.app.goViewpoint = goViewpoint;
window.app.applyVisibility = applyVisibility; window.app.setInteriorLights = setInteriorLights; window.app.setHQ = (v) => { hq = v; }; window.app.updateClip = updateClip; window.app.sunDirection = sunDirection;

// frame-exact rendering for recording the tour video (tools/record_tour.cjs)
window.app.tour = tour;
// 360 frame: a cube map around the eye, unwrapped to an equirect centred on the walking direction
let pano3 = null;
window.app.tourFrame360 = (t, dt, W = 3072, face = 1024) => {
  if (S.mode !== 'tour') { setMode('tour'); tour.playing = false; }
  tour.pose(t, dt);
  if (!pano3 || pano3.W !== W) {
    const rt = new THREE.WebGLCubeRenderTarget(face, { type: THREE.HalfFloatType, generateMipmaps: false });
    const cc = new THREE.CubeCamera(0.05, 2000, rt);
    const mat = new THREE.ShaderMaterial({
      uniforms: { cube: { value: rt.texture }, yaw: { value: 0 } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `uniform samplerCube cube; uniform float yaw; varying vec2 vUv;
        #include <common>
        void main(){
          float lon = (vUv.x - 0.5) * 6.2831853, lat = (vUv.y - 0.5) * 3.1415927;
          vec3 d = vec3(sin(lon) * cos(lat), sin(lat), -cos(lon) * cos(lat));
          float c = cos(yaw), s = sin(yaw);
          d = vec3(c * d.x + s * d.z, d.y, -s * d.x + c * d.z);
          gl_FragColor = vec4(textureCube(cube, d).rgb, 1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      toneMapped: true, depthTest: false, depthWrite: false,
    });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); quad.frustumCulled = false;
    const qs = new THREE.Scene(); qs.add(quad);
    pano3 = { W, rt, cc, mat, qs, cam: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) };
    renderer.setPixelRatio(1); renderer.setSize(W, W / 2, false);
    scene.add(cc);
  }
  // only the K nearest room lights matter (range 11 m): keep a fixed pool of K lights and move them
  // to the nearest fixtures each frame (constant light count = no shader recompiles, ~5x faster shading)
  if (!pano3.pool) {
    const lg = []; S.model.traverse((o) => { if (o.userData?.lights) lg.push(o); });
    const all = []; lg.forEach((g) => g.children.forEach((l) => { if (l.isPointLight) all.push(l); }));
    pano3.src = all.map((l) => l.getWorldPosition(new THREE.Vector3()));
    pano3.pool = all.slice(0, 6); all.slice(6).forEach((l) => { l.visible = false; });
  }
  const near = pano3.src.map((p, i) => [p.distanceToSquared(camera.position), i]).sort((a, b) => a[0] - b[0]).slice(0, pano3.pool.length);
  pano3.pool.forEach((l, k) => { l.parent.worldToLocal(l.position.copy(pano3.src[near[k][1]])); });
  pano3.cc.position.copy(camera.position);
  pano3.cc.update(renderer, scene);
  pano3.mat.uniforms.yaw.value = tour.yaw;
  renderer.render(pano3.qs, pano3.cam);
  return renderer.domElement.toDataURL('image/jpeg', 0.9);
};
window.app.tourFrame = (t, dt) => {
  if (S.mode !== 'tour') { setMode('tour'); tour.playing = false; }
  tour.pose(t, dt);
  if (hq) composer.render(dt); else renderer.render(scene, camera);
  return renderer.domElement.toDataURL('image/jpeg', 0.92);
};
