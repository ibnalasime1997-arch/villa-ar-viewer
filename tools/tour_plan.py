"""Plan an eye-level guided tour through the villa (A* on a 0.1 m grid that
prefers the middle of corridors), stitch in the stair flights, write
app/models/tour.json.  Usage: python3 tools/tour_plan.py"""
import json, heapq, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

spec = json.load(open('app/models/villa-spec.json'))
LV = spec['levels']
R = 0.1; NX, NZ = 240, 360
CLEAR = 0.22   # metres kept free around the eye (body radius + margin)

def raster(polys, holes_list=()):
    im = Image.new('L', (NZ, NX), 0); d = ImageDraw.Draw(im)
    for poly in polys:
        d.polygon([(z / R, x / R) for x, z in poly], fill=1)
    for h in holes_list:
        d.polygon([(z / R, x / R) for x, z in h], fill=0)
    return np.array(im, bool)

def grid(L):
    base = LV[L]
    fl = [p for p in spec['prisms'] if p['layer'] == 'floors' and p['level'] == L][0]
    floor = raster([fl['outer']], fl['holes'])
    obs = []
    for p in spec['prisms']:
        if p['layer'] in ('walls_ext', 'walls_int', 'windows', 'doors', 'furniture', 'stairs') \
                and p['y1'] > base + 0.12 and p['y0'] < base + 1.9:
            obs.append(p['outer'])
    for it in spec.get('items', []):
        if it['level'] != L or it['t'] in ('rug', 'curtain', 'pendant', 'hood', 'kupper', 'towel', 'elevator'): continue
        w, d = it.get('w', 0.5), it.get('d', 0.5)
        if it['t'] == 'dining': w, d = w + 1.0, d + 1.0          # chairs around the table
        ex, ez = (d, w) if it.get('fx', 0) else (w, d)
        x, z = it['x'], it['z']
        obs.append([[x - ex / 2, z - ez / 2], [x + ex / 2, z - ez / 2], [x + ex / 2, z + ez / 2], [x - ex / 2, z + ez / 2]])
    occ = raster(obs) | ~floor
    dist = ndimage.distance_transform_edt(~occ) * R
    return occ, dist

def astar(dist, a, b):
    free = dist >= CLEAR
    cost = 1 + 14 * np.clip((1.6 - dist) / 1.6, 0, 1) ** 2
    s = (round(a[0] / R), round(a[1] / R)); g = (round(b[0] / R), round(b[1] / R))
    def snap(c, nm):
        if free[c]: return c
        ii, jj = np.nonzero(free[max(0, c[0] - 12):c[0] + 13, max(0, c[1] - 12):c[1] + 13])
        if not len(ii): raise SystemExit(f'{nm} {c} blocked')
        k = np.argmin((ii - min(12, c[0])) ** 2 + (jj - min(12, c[1])) ** 2)
        n = (int(ii[k]) + max(0, c[0] - 12), int(jj[k]) + max(0, c[1] - 12))
        print(f'  snapped {nm} {c} -> {n}'); return n
    s = snap(s, 'start'); g = snap(g, 'goal')
    D = {s: 0}; prev = {}; pq = [(0, s)]
    nb = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    while pq:
        f, c = heapq.heappop(pq)
        if c == g: break
        dc = D[c]
        for dx, dz, w in nb:
            n = (c[0] + dx, c[1] + dz)
            if not (0 <= n[0] < NX and 0 <= n[1] < NZ) or not free[n]: continue
            nd = dc + w * cost[n]
            if nd < D.get(n, 1e18):
                D[n] = nd; prev[n] = c
                heapq.heappush(pq, (nd + math.hypot(g[0] - n[0], g[1] - n[1]), n))
    else:
        raise SystemExit(f'no path {a}->{b}')
    path = [g]
    while path[-1] != s: path.append(prev[path[-1]])
    return [(c[0] * R, c[1] * R) for c in reversed(path)]

def simplify(pts, tol=0.12):
    if len(pts) < 3: return pts
    a, b = np.array(pts[0]), np.array(pts[-1]); ab = b - a; L = np.linalg.norm(ab) or 1
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        p = np.array(pts[i]); d = abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / L
        if d > dmax: dmax, idx = d, i
    if dmax > tol: return simplify(pts[:idx + 1], tol)[:-1] + simplify(pts[idx:], tol)
    return [pts[0], pts[-1]]

grids = {L: grid(L) for L in (0, 1, 2)}

def route(L, *wps):
    out = []
    for a, b in zip(wps, wps[1:]):
        seg = astar(grids[L][1], a, b)
        out += seg if not out else seg[1:]
    return [[x, LV[L], z] for x, z in simplify(out)]

# ---------------- the tour ----------------
# rooms named on the plans (from the spec); wet rooms, stores and the lift are skipped
SHOW = ('majlis', 'dining', 'mashab', 'hall', 'bed', 'kitchen', 'master', 'dressing', 'coffee', 'driver', 'maid')
rooms = []
for r in spec.get('rooms', []):
    if r['kind'] not in SHOW: continue
    x0, z0, x1, z1 = r['box']
    if any(q['level'] == r['level'] and abs(q['x'] - (x0 + x1) / 2) < 0.8 and abs(q['z'] - (z0 + z1) / 2) < 0.8 for q in rooms): continue
    rooms.append({'level': r['level'], 'kind': r['kind'], 'x': (x0 + x1) / 2, 'z': (z0 + z1) / 2})
main = {}
for L in (0, 1, 2):
    lab, n = ndimage.label(grids[L][1] >= CLEAR)
    sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    main[L] = lab == (1 + int(np.argmax(sz)))

def centre(L, x, z, r=2.6):
    """most open spot of the main walkable area near a room label"""
    ii, jj = np.mgrid[0:NX, 0:NZ]
    d2 = (ii * R - x) ** 2 + (jj * R - z) ** 2
    m = main[L] & (d2 < r * r)
    if not m.any(): m = main[L] & (d2 == d2[main[L]].min())
    score = np.where(m, np.minimum(grids[L][1], 1.4) - 0.25 * np.sqrt(d2), -1e9)
    i, j = np.unravel_index(np.argmax(score), score.shape)
    return (i * R, j * R)

STOPS = []
def tour_level(L, start, order, end):
    cs = [centre(L, rooms[k]['x'], rooms[k]['z']) for k in order]
    STOPS.extend([c[0], LV[L], c[1]] for c in cs)
    wps = [start] + cs + ([end] if end else [])
    return route(L, *wps)

T = []
add = lambda pts, label=None: T.append({'label': label, 'pts': pts})
idx = lambda L, kind=None: [i for i, r in enumerate(rooms) if r['level'] == L and (kind is None or r['kind'] == kind)]
def near_first(L, start, ids):
    out, cur, left = [], start, list(ids)
    while left:
        k = min(left, key=lambda i: math.dist(cur, (rooms[i]['x'], rooms[i]['z'])))
        out.append(k); left.remove(k); cur = (rooms[k]['x'], rooms[k]['z'])
    return out
# Ground floor: front yard -> main entrance -> every room -> foot of the stair
add([[10.45, LV[0], 31.6], [10.45, LV[0], 29.6]], 'entrance')
add(tour_level(0, (10.45, 28.4), near_first(0, (10.4, 28), idx(0)), (11.5, 9.3)), 'ground')
# stair GF -> FF (three flights round the well)
add([[11.5, LV[0], 8.45], [11.5, 1.85, 5.95], [11.45, 2.02, 5.25], [10.85, 2.19, 5.22],
     [8.65, 3.24, 5.22], [7.95, 3.42, 5.3], [7.94, 3.59, 5.95], [7.94, LV[1], 7.45]], 'stair1')
add(tour_level(1, (7.94, 7.9), near_first(1, (7.9, 7.9), idx(1)), (7.3, 16.1)), 'first')
# stair FF -> 2F (U stair)
add([[6.85, LV[1], 16.1], [3.5, 6.1, 16.1], [2.8, 6.21, 16.6], [3.5, 6.28, 17.3], [6.5, LV[2], 17.3]], 'stair2')
add(tour_level(2, (7.1, 17.3), near_first(2, (7.1, 17.3), idx(2)), None), 'annex')

pts = [p for seg in T for p in seg['pts']]
json.dump({'eye': 1.5, 'speed': 1.0, 'stops': [[round(v, 2) for v in c] for c in STOPS], 'segments': T}, open('app/models/tour.json', 'w'))
print(len(pts), 'points', round(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])), 1), 'm')
# debug maps
for L in (0, 1, 2):
    occ, dist = grids[L]
    im = Image.fromarray(np.where(occ, 60, np.where(dist < CLEAR, 180, 255)).astype(np.uint8)).convert('RGB').resize((NZ * 3, NX * 3), 0)
    d = ImageDraw.Draw(im)
    q = [(p[2] / R * 3, p[0] / R * 3) for p in pts if abs(p[1] - LV[L]) < 0.01 or (L < 2 and LV[L] < p[1] < LV[L + 1])]
    if len(q) > 1: d.line(q, fill=(220, 0, 0), width=3)
    im.save(f'/tmp/tour/route{L}.png')
