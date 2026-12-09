# Converts the uploaded floor-plan PDF (vector) into a JSON building description in metres.
import sys, json, math, pymupdf as fitz
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
# per page: (east boundary x, north boundary y, points per metre), read from the plot outline (22.00 x 32.56)
PAGES = {2: (771.1, 410.5, 17.21), 3: (771.7, 420.7, 18.93), 4: (771.7, 420.7, 18.93)}
def to_m(pg, x, y):
    ex, ny, s = PAGES[pg]
    return ((y - ny) / s, (ex - x) / s)   # X: north(0) -> south(22), Z: east(0) -> street/west(32.56)

d = fitz.open(sys.argv[1])
out = {'levels': []}
for pg in (2, 3, 4):
    p = d[pg]; polys = []; blue = []; orange = []
    for x in p.get_drawings():
        f = x.get('fill'); c = x.get('color')
        if f and tuple(round(v, 2) for v in f) == (0.5, 0.5, 0.5):
            P = []
            for it in x['items']:
                if it[0] == 'l': P += [it[1], it[2]]
                elif it[0] == 'c': P += [it[1], it[4]]
                elif it[0] == 're': r = it[1]; P += [r.tl, r.tr, r.br, r.bl]
                elif it[0] == 'qu': q = it[1]; P += [q.ul, q.ur, q.lr, q.ll]
            Q = []
            for a in P:
                m = to_m(pg, a.x, a.y)
                if not Q or math.dist(Q[-1], m) > 1e-3: Q.append(m)
            if len(Q) >= 3:
                poly = Polygon(Q).buffer(0)
                if poly.area > 0.005: polys.append(poly)
        if c and not f:
            k = tuple(round(v, 2) for v in c)
            for it in x['items']:
                if it[0] == 'l':
                    a, b = to_m(pg, it[1].x, it[1].y), to_m(pg, it[2].x, it[2].y)
                    if k == (0.0, 0.0, 1.0): blue.append((a, b))
    walls = unary_union(polys)
    wl = list(walls.geoms) if walls.geom_type == 'MultiPolygon' else [walls]
    # ---- openings: pairs of short, parallel, facing end-edges ----
    ends = []
    for w in wl:
        cs = list(w.exterior.coords)
        for a, b in zip(cs, cs[1:]):
            L = math.dist(a, b)
            if 0.1 <= L <= 0.45:
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
                if w.contains(Point(mx + nx * 0.05, my + ny * 0.05)): nx, ny = -nx, -ny   # make it point outward
                ends.append((mx, my, (b[0] - a[0]) / L, (b[1] - a[1]) / L, L, nx, ny))
    ops = []; used = set()
    cand = []
    for i, e in enumerate(ends):
        for j, f in enumerate(ends):
            if j <= i: continue
            if abs(e[2] * f[3] - e[3] * f[2]) > 0.05: continue            # parallel
            dx, dy = f[0] - e[0], f[1] - e[1]; D = math.hypot(dx, dy)
            if not (0.55 <= D <= 3.3): continue
            if (dx * e[5] + dy * e[6]) / D < 0.9 or (dx * f[5] + dy * f[6]) / D > -0.9: continue
            if abs(dx * e[2] + dy * e[3]) / D > 0.08: continue           # gap axis perpendicular to edge
            if abs(e[4] - f[4]) > 0.08: continue
            line = LineString([(e[0], e[1]), (f[0], f[1])])
            if line.buffer(-0.0).length and walls.intersection(line.buffer(0.02)).area > 0.02 * D * 0.5: continue  # wall in between
            cand.append((D, i, j, line))
    cand.sort()
    for D, i, j, line in cand:
        if i in used or j in used: continue
        used.add(i); used.add(j)
        e = ends[i]; t = e[4]
        # count blue (window) lines lying inside the gap, parallel to the gap axis
        ax = ((ends[j][0] - e[0]) / D, (ends[j][1] - e[1]) / D)
        rect = line.buffer(t / 2 + 0.05, cap_style=2)
        nb = 0
        for a, b in blue:
            L = math.dist(a, b)
            if L < 0.4 * D: continue
            if abs(((b[0] - a[0]) * ax[1] - (b[1] - a[1]) * ax[0]) / L) > 0.05: continue
            if rect.contains(LineString([a, b]).interpolate(0.5, normalized=True)): nb += 1
        kind = 'window' if nb >= 2 else ('door' if D <= 1.6 else 'opening')
        ops.append({'a': list(line.coords[0]), 'b': list(line.coords[1]), 't': round(t, 3), 'kind': kind})
    # ---- windows: bands of >=3 parallel blue lines (glazing symbol) ----
    segs = []
    for a, b in blue:
        L = math.dist(a, b)
        if L < 0.6: continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        if abs(ux) > 0.99: segs.append(('h', a[1], min(a[0], b[0]), max(a[0], b[0])))
        elif abs(uy) > 0.99: segs.append(('v', a[0], min(a[1], b[1]), max(a[1], b[1])))
    wins = []
    for o in ('h', 'v'):
        ss = sorted([q for q in segs if q[0] == o], key=lambda q: q[1])
        done = [False] * len(ss)
        for i, q in enumerate(ss):
            if done[i]: continue
            grp = [q]; done[i] = True
            for j in range(i + 1, len(ss)):
                r = ss[j]
                if r[1] - q[1] > 0.4: break
                if not done[j] and abs(r[2] - q[2]) < 0.15 and abs(r[3] - q[3]) < 0.15: grp.append(r); done[j] = True
            if len(grp) >= 3:
                c = sum(g[1] for g in grp) / len(grp); s0 = min(g[2] for g in grp); s1 = max(g[3] for g in grp)
                th = max(g[1] for g in grp) - min(g[1] for g in grp)
                a, b = ((s0, c), (s1, c)) if o == 'h' else ((c, s0), (c, s1))
                wins.append({'a': [round(a[0], 3), round(a[1], 3)], 'b': [round(b[0], 3), round(b[1], 3)], 't': round(max(th, 0.15), 3), 'kind': 'window'})
    # drop door/openings that coincide with a window
    def near(o, w):
        return LineString([o['a'], o['b']]).buffer(0.3).contains(Point(*[(w['a'][k] + w['b'][k]) / 2 for k in (0, 1)]))
    ops = [o for o in ops if not any(near(o, w) for w in wins)] + wins
    # footprint = walls closed and filled
    solid = unary_union([walls] + [LineString([o['a'], o['b']]).buffer(0.12, cap_style=2) for o in ops])
    R = float(sys.argv[3]) if len(sys.argv) > 3 else 2.2
    closed = solid.buffer(R, join_style=2).buffer(-R, join_style=2)
    fl = list(closed.geoms) if closed.geom_type == 'MultiPolygon' else [closed]
    foot = [Polygon(g.exterior) for g in fl if g.area > 4]
    rnd = lambda cs: [[round(x, 3), round(y, 3)] for x, y in cs]
    out['levels'].append({
        'walls': [{'outer': rnd(w.exterior.coords), 'holes': [rnd(h.coords) for h in w.interiors]} for w in wl],
        'openings': ops,
        'footprint': [rnd(f.exterior.coords) for f in foot],
    })
    print(pg, 'walls', len(wl), 'ends', len(ends), 'openings', len(ops), {k: sum(o['kind'] == k for o in ops) for k in ('door', 'window', 'opening')}, 'foot', [round(f.area, 1) for f in foot])
json.dump(out, open(sys.argv[2], 'w'))
