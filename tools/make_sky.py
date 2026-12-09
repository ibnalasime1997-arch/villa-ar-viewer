# Procedural clear-blue sky with scattered cumulus and a green tree line on the
# horizon (like the client perspectives). Writes the background JPG (4k) and the
# lighting HDR (1k, no sun disc: the sun is the scene's directional light).
import numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from hdrio import write_hdr
rng = np.random.default_rng(11)
def fbm_tex(n=1024, oct=7):
    t = np.zeros((n, n), np.float32); amp = 1; tot = 0
    for o in range(oct):
        g = 4 * 2 ** o
        r = rng.random((g, g)).astype(np.float32)
        r = np.pad(r, 2, mode='wrap')
        im = Image.fromarray(r).resize(((g + 4) * n // g, (g + 4) * n // g), Image.BICUBIC)
        a = np.asarray(im)[2 * n // g: 2 * n // g + n, 2 * n // g: 2 * n // g + n]
        t += amp * a; tot += amp; amp *= 0.5
    return t / tot
N1 = fbm_tex(); N2 = fbm_tex(512, 6); NT = fbm_tex(1024, 6)
def sample(T, u, v):
    n = T.shape[0]; return map_coordinates(T, [(v * n) % n, (u * n) % n], order=1, mode='wrap')
def sky(W, H):
    j, i = np.mgrid[0:H, 0:W].astype(np.float32)
    phi = (i + 0.5) / W * 2 * np.pi; th = (j + 0.5) / H * np.pi   # th 0 = zenith
    el = np.pi / 2 - th; dy = np.cos(th); dx = np.sin(th) * np.cos(phi); dz = np.sin(th) * np.sin(phi)
    e = np.clip(el / (np.pi / 2), 0, 1)
    zen = np.array([0.05, 0.16, 0.52]); hor = np.array([0.50, 0.64, 0.82])
    k = (1 - e) ** 4.0
    col = zen * (1 - k[..., None]) + hor * k[..., None]
    # cumulus on a flat layer
    up = np.maximum(dy, 0.02)
    u = dx / up * 0.11 + 0.3; v = dz / up * 0.11 + 0.7
    c = sample(N1, u, v) * 0.7 + sample(N2, u * 3.1, v * 3.1) * 0.3
    cov = np.clip((c - 0.585) / 0.07, 0, 1) ** 0.8
    cov *= np.clip((el - 0.015) / 0.12, 0, 1)                                     # thin out at the horizon haze
    shade = np.clip((c - 0.56) / 0.2, 0, 1)                                        # thicker = darker base
    cloud = np.array([1.35, 1.33, 1.30])[None, None] * (1 - 0.45 * shade[..., None]) + np.array([0.0, 0.02, 0.06]) * shade[..., None]
    col = col * (1 - cov[..., None]) + cloud * cov[..., None]
    # tree line: noisy silhouette up to ~2.6 deg, dark green with haze
    prof = np.full(W, 0.004, np.float32); cols = np.arange(W) / W * 2 * np.pi
    r2 = np.random.default_rng(5)
    for _ in range(900):
        p = r2.random() * 2 * np.pi; h = np.radians(0.5 + r2.random() ** 2 * 1.6); w = h * (0.7 + r2.random() * 0.8)
        d = np.angle(np.exp(1j * (cols - p))); m = np.abs(d) < w
        prof[m] = np.maximum(prof[m], h * np.sqrt(1 - (d[m] / w) ** 2) * (0.92 + 0.08 * r2.random()))
    tl = prof[np.clip((phi / (2 * np.pi) * W).astype(int), 0, W - 1)]
    tl = tl + 0.0025 * (sample(N2, phi * 12, el * 90) - 0.5)
    tree = (el < tl) & (el > -0.01)
    lit = (0.5 + 0.9 * sample(N1, phi * 3, el * 60) + 0.3 * sample(N2, phi * 1.3, el * 25))[..., None] + 0.25 * np.clip((el / np.maximum(tl, 1e-3)), 0, 1)[..., None]
    tcol = np.array([0.07, 0.12, 0.05]) * lit
    haze = 0.14
    tcol = tcol * (1 - haze) + hor * haze * 0.8
    col = np.where(tree[..., None], tcol, col)
    # ground below: lawn fading into haze
    g = el < -0.01
    gcol = np.array([0.17, 0.155, 0.13]) * (0.85 + 0.3 * sample(N1, dx * 4, dz * 4)[..., None])
    col = np.where(g[..., None], gcol, col)
    return col.astype(np.float32)
out = sys.argv[1]
write_hdr(f'{out}/sky_clouds_1k.hdr', sky(1024, 512))
bg = sky(4096, 2048)
srgb = np.where(bg <= 0.0031308, bg * 12.92, 1.055 * np.power(np.clip(bg, 0, None), 1 / 2.4) - 0.055)
Image.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(f'{out}/sky_clouds_4k.jpg', quality=88)
print('ok')
