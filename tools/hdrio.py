import numpy as np
def read_hdr(path):
    d = open(path, 'rb').read(); i = 0
    while True:
        j = d.index(b'\n', i); line = d[i:j]; i = j + 1
        if line.startswith(b'-Y'): h, w = int(line.split()[1]), int(line.split()[3]); break
    out = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        if d[i] == 2 and d[i + 1] == 2:
            i += 4
            for c in range(4):
                x = 0
                while x < w:
                    n = d[i]; i += 1
                    if n > 128: n -= 128; out[y, x:x + n, c] = d[i]; i += 1
                    else: out[y, x:x + n, c] = np.frombuffer(d[i:i + n], np.uint8); i += n
                    x += n
        else:
            out[y] = np.frombuffer(d[i:i + w * 4], np.uint8).reshape(w, 4); i += w * 4
    e = out[..., 3].astype(np.float32)
    f = np.where(e > 0, np.ldexp(1.0, (e - 136).astype(np.int32)), 0)
    return out[..., :3].astype(np.float32) * f[..., None]
def write_hdr(path, img):
    v = img.max(axis=2); m, e = np.frexp(v); sc = np.where(v > 1e-32, m * 256.0 / np.maximum(v, 1e-32), 0)
    rgbe = np.zeros(img.shape[:2] + (4,), np.uint8)
    rgbe[..., :3] = np.clip(img * sc[..., None], 0, 255).astype(np.uint8)
    rgbe[..., 3] = np.where(v > 1e-32, e + 128, 0).astype(np.uint8)
    h, w = img.shape[:2]
    with open(path, 'wb') as f:
        f.write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (h, w)); f.write(rgbe.tobytes())
