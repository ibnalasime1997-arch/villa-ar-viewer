// Maps any mesh to an architectural layer. Uses explicit userData.layer first
// (our villa, or glTF "extras"), then keywords in node / material names as
// exported by Revit, SketchUp, ArchiCAD, Twinmotion etc. (English + Arabic).
export const LAYER_ORDER = ['site', 'structure', 'floors', 'walls_ext', 'walls_int', 'windows', 'doors', 'roof', 'ceilings', 'stairs', 'furniture', 'lighting', 'plumbing', 'mep'];

export const LAYER_COLORS = { site: '6f9a4a', structure: '9c9a94', floors: 'c9b79a', walls_ext: 'e9dcc6', walls_int: 'f4f1ec', windows: '8fb8cc', doors: '8b5a36', roof: 'b9b5ad', ceilings: 'ffffff', stairs: 'd8c6a4', furniture: '4b525c', lighting: 'ffe600', plumbing: 'dfe7ee', mep: 'c96f3b' };

const RULES = [
  ['windows', /window|glaz|glass|curtain.?panel|mullion|نافذ|شباك|زجاج/i],
  ['doors', /door|gate|باب|ابواب|أبواب/i],
  ['stairs', /stair|railing|handrail|balust|ramp|درج|سلم|درابزين/i],
  ['roof', /roof|canopy|parapet|سقف|سطح|مظل|دروة/i],
  ['ceilings', /ceiling|soffit|اسقف مستعار|جبس/i],
  ['structure', /column|beam|struct|framing|foundation|footing|slab|عمود|اعمدة|جسر|كمرة|خرسان|بلاطة/i],
  ['floors', /floor|tile|pavement|أرضي|ارضي|بلاط/i],
  ['furniture', /furn|casework|chair|table|sofa|bed|cabinet|kitchen|اثاث|أثاث|كرسي|طاولة|سرير/i],
  ['lighting', /light.?fixture|lamp|luminaire|إنارة|انارة/i],
  ['plumbing', /plumb|toilet|sink|basin|wc|bath|صحي|مغسلة/i],
  ['mep', /duct|pipe|mechanical|electrical|hvac|conduit|تكييف|مواسير/i],
  ['site', /topo|site|terrain|planting|tree|palm|grass|landscape|parking|road|pool|موقع|شجر|نخيل|عشب|مسبح/i],
  ['walls_ext', /exterior.?wall|external.?wall|facade|curtain.?wall|cladding|واجه|جدار خارجي/i],
  ['walls_int', /wall|partition|جدار|حائط|جدران/i],
];

export function classifyLayer(mesh, root) {
  for (let o = mesh; o && o !== root.parent; o = o.parent) if (o.userData?.layer) return o.userData.layer;
  const names = [];
  for (let o = mesh; o && o !== root.parent; o = o.parent) if (o.name) names.push(o.name);
  const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
  for (const m of mats) if (m?.name) names.push(m.name);
  const text = names.join(' ');
  for (const [k, re] of RULES) if (re.test(text)) return k;
  // fall back to the top-level child of the model (keeps the author's grouping)
  let top = mesh; while (top.parent && top.parent !== root) top = top.parent;
  return `other:${top.parent === root && top.name ? top.name : 'model'}`;
}
