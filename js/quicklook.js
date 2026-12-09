// iPhone / iPad: AR Quick Look. Exports the visible part of the model to USDZ
// (or reuses an imported .usdz) and opens it with an <a rel="ar"> link.
import * as THREE from 'three';
import { USDZExporter } from 'three/addons/exporters/USDZExporter.js';

export const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
export const quickLookSupported = () => { const a = document.createElement('a'); return !!(a.relList && a.relList.supports && a.relList.supports('ar')); };

let lastUrl = null;
export async function exportVisibleUSDZ(content, scale = 1) {
  content.updateMatrixWorld(true);
  const out = new THREE.Group();
  content.traverse((o) => {
    if (!o.isMesh) return;
    for (let p = o; p && p !== content.parent; p = p.parent) if (!p.visible) return;
    const m = new THREE.Mesh(o.geometry, o.material);
    // position relative to the content's parent (placement), then apply display scale
    m.matrixAutoUpdate = false;
    m.matrix.copy(content.parent.matrixWorld).invert().multiply(o.matrixWorld);
    m.matrix.premultiply(new THREE.Matrix4().makeScale(scale, scale, scale));
    m.matrix.decompose(m.position, m.quaternion, m.scale);
    m.matrixAutoUpdate = true;
    out.add(m);
  });
  const exporter = new USDZExporter();
  const data = await exporter.parseAsync(out, {
    quickLookCompatible: true,
    ar: { anchoring: { type: 'plane' }, planeAnchoring: { alignment: 'horizontal' } },
  });
  return new Blob([data], { type: 'model/vnd.usdz+zip' });
}

export async function openQuickLook(content, S, scale) {
  let url = S.usdzUrl && scale === 1 ? S.usdzUrl : null;
  if (!url) {
    const blob = await exportVisibleUSDZ(content, scale);
    if (lastUrl) URL.revokeObjectURL(lastUrl);
    url = lastUrl = URL.createObjectURL(blob);
  }
  const a = document.createElement('a');
  a.rel = 'ar';
  a.href = `${url}#allowsContentScaling=1`;
  a.appendChild(document.createElement('img'));
  document.body.appendChild(a);
  a.click();
  setTimeout(() => a.remove(), 1000);
}
