"""Furnishes the villa from the floor plans.

Room names come from the Arabic labels drawn on the plans (tools/labels.json),
bathrooms from the WC symbols (tools/fixtures.json) and the small unnamed rooms
next to bedrooms.  Every room gets a box (the largest axis rectangle around the
label that stays inside the walls), its doors and windows are found on the box
sides, and furniture is placed against free wall spans without blocking doors.
Produces `items` (detailed furniture built in app/js/furniture.js) and extra
prisms (wall tiles, gypsum ceilings) through the caller's add().
"""
import json, math
from shapely.geometry import Polygon, LineString, Point, box

HERE = __file__.rsplit('/', 1)[0]
LABELS = json.load(open(f'{HERE}/labels.json'))
FIXTURES = json.load(open(f'{HERE}/fixtures.json'))
SHAFT = (7.45, 19.0, 9.25, 21.3)      # small square repeated on every floor at the same place: lift


def furnish(add, LV, TOP, SLAB, P, regions, blocked):
    """regions(i) -> free polygons of level i; blocked(i) -> polygon the boxes may not cross (voids/stairs)"""
    items, lights = [], []

    def ceil_y(i): return (LV[i + 1] if i < 2 else TOP) - SLAB

    def grow(reg, x, z, cap, i):
        bx = box(x - 0.1, z - 0.1, x + 0.1, z + 0.1)
        if not reg.buffer(0.01).contains(bx): return None
        bl = blocked(i)
        for _ in range(90):
            grown = False
            for d in ((-0.1, 0, 0, 0), (0, -0.1, 0, 0), (0, 0, 0.1, 0), (0, 0, 0, 0.1)):
                b = bx.bounds; c = box(b[0] + d[0], b[1] + d[1], b[2] + d[2], b[3] + d[3]); cb = c.bounds
                if cb[2] - cb[0] > cap or cb[3] - cb[1] > cap: continue
                if reg.buffer(0.01).contains(c) and not c.intersects(bl): bx = c; grown = True
            if not grown: break
        return bx

    # ---------------- rooms ----------------
    rooms = []
    for i in range(3):
        regs = regions(i)
        used = set()
        for lb in [l for l in LABELS if l['level'] == i]:
            k = next((n for n, r in enumerate(regs) if r.contains(Point(lb['x'], lb['z']))), None)
            if k is None: print('label outside rooms', lb); continue
            cap = 3.4 if lb['kind'] in ('bath',) else 7.0
            if lb['kind'] in ('kitchen', 'driver', 'maid', 'wardrobe', 'laundry', 'storage', 'coffee'): cap = 5.5
            b = grow(regs[k], lb['x'], lb['z'], cap, i)
            if b is None: continue
            rooms.append({'level': i, 'kind': lb['kind'], 'box': b, 'ar': lb['ar']}); used.add(k)
        # WC symbols inside big open areas -> bathroom box around the symbol
        for f in [f for f in FIXTURES if f['level'] == i and f['type'] == 'toilet']:
            if any(r['level'] == i and r['box'].buffer(0.3).contains(Point(f['x'], f['z'])) for r in rooms): continue
            k = next((n for n, r in enumerate(regs) if r.buffer(0.25).contains(Point(f['x'], f['z']))), None)
            if k is None: continue
            reg = regs[k]
            if reg.area < 14:
                rooms.append({'level': i, 'kind': 'bath', 'box': box(*reg.bounds).intersection(reg.envelope), 'reg': reg}); used.add(k)
            else:
                b = grow(reg, *nearest_inside(reg, f['x'], f['z']), 3.0, i)
                if b is not None: rooms.append({'level': i, 'kind': 'bath', 'box': b})
        # unnamed small rooms: lift shaft, or bathrooms
        for n, r in enumerate(regs):
            if n in used: continue
            x0, z0, x1, z1 = r.bounds
            if abs(x0 - SHAFT[0]) < 0.3 and abs(z0 - SHAFT[1]) < 0.5:
                rooms.append({'level': i, 'kind': 'lift', 'box': box(*r.bounds)}); continue
            if any(rm['level'] == i and rm['box'].intersects(r.buffer(-0.2)) for rm in rooms): continue
            w, d = x1 - x0, z1 - z0
            if 1.6 <= r.area <= 12 and min(w, d) >= 1.1 and max(w, d) <= 4.2:
                rooms.append({'level': i, 'kind': 'bath', 'box': box(*r.bounds).intersection(r.minimum_rotated_rectangle), 'reg': r})
    # big bathroom between master bedroom and dressing on FF = master bath
    for r in rooms:
        if r['kind'] == 'bath' and r['box'].area > 8: r['kind'] = 'masterbath'

    # ---------------- openings per room side ----------------
    def openings(i):
        return [o for o in P['levels'][i]['openings']]

    def sides_of(rm):
        x0, z0, x1, z1 = rm['box'].bounds
        S = {'x0': {'pos': x0, 'lo': z0, 'hi': z1, 'f': (1, 0), 'axis': 'z'},
             'x1': {'pos': x1, 'lo': z0, 'hi': z1, 'f': (-1, 0), 'axis': 'z'},
             'z0': {'pos': z0, 'lo': x0, 'hi': x1, 'f': (0, 1), 'axis': 'x'},
             'z1': {'pos': z1, 'lo': x0, 'hi': x1, 'f': (0, -1), 'axis': 'x'}}
        for s in S.values(): s['doors'] = []; s['wins'] = []
        for o in openings(rm['level']):
            (ax, az), (bx_, bz) = o['a'], o['b']
            along_z = abs(bz - az) > abs(bx_ - ax)
            for k, s in S.items():
                if (s['axis'] == 'z') != along_z: continue
                p = (ax + bx_) / 2 if along_z else (az + bz) / 2
                q0, q1 = (min(az, bz), max(az, bz)) if along_z else (min(ax, bx_), max(ax, bx_))
                if abs(p - s['pos']) < 0.45 and q1 > s['lo'] - 0.05 and q0 < s['hi'] + 0.05:
                    (s['wins'] if o['kind'] == 'window' else s['doors']).append((q0, q1))
        return S

    def spans(s, avoid_win, pad=0.12):
        cuts = [(a - pad, b + pad) for a, b in s['doors']] + ([(a - 0.05, b + 0.05) for a, b in s['wins']] if avoid_win else [])
        out = [(s['lo'] + 0.02, s['hi'] - 0.02)]
        for a, b in sorted(cuts):
            nxt = []
            for lo, hi in out:
                if b <= lo or a >= hi: nxt.append((lo, hi)); continue
                if a > lo: nxt.append((lo, a))
                if b < hi: nxt.append((b, hi))
            out = nxt
        return [(lo, hi) for lo, hi in out if hi - lo > 0.3]

    # ---------------- placement helpers ----------------
    def footprint(s, c, w, d, off=0.0):
        f = s['f']
        if s['axis'] == 'z':
            x = s['pos'] + f[0] * (off + d / 2); return box(x - d / 2, c - w / 2, x + d / 2, c + w / 2), (x, c)
        z = s['pos'] + f[1] * (off + d / 2); return box(c - w / 2, z - d / 2, c + w / 2, z + d / 2), (c, z)

    def try_put(rm, occ, side, t, c, w, d, y=0.0, off=0.0, clear=0.0, **kw):
        S = rm['S']; s = S[side]
        fp, (x, z) = footprint(s, c, w, d, off)
        if not rm['box'].buffer(0.02).contains(fp): return None
        chk = fp.buffer(clear, join_style=2) if clear else fp
        if any(chk.intersects(o.buffer(-0.01)) for o in occ): return None
        occ.append(fp)
        it = {'t': t, 'level': rm['level'], 'x': round(x, 3), 'y': round(LV[rm['level']] + y, 3), 'z': round(z, 3), 'fx': s['f'][0], 'fz': s['f'][1], 'w': round(w, 3), 'd': round(d, 3)}
        it.update(kw); items.append(it)
        return fp

    def free(rm, x, z, t, w, d, fx, fz, occ, y=0.0, **kw):
        fp = box(x - (d if fx else w) / 2, z - (w if fx else d) / 2, x + (d if fx else w) / 2, z + (w if fx else d) / 2)
        if not rm['box'].buffer(0.02).contains(fp) or any(fp.intersects(o.buffer(-0.01)) for o in occ): return None
        occ.append(fp)
        it = {'t': t, 'level': rm['level'], 'x': round(x, 3), 'y': round(LV[rm['level']] + y, 3), 'z': round(z, 3), 'fx': fx, 'fz': fz, 'w': round(w, 3), 'd': round(d, 3)}
        it.update(kw); items.append(it); return fp

    def door_zones(rm):
        zs = []
        for k, s in rm['S'].items():
            for a, b in s['doors']:
                fp, _ = footprint(s, (a + b) / 2, (b - a) + 0.2, 1.0)
                zs.append(fp)
        return zs

    def best_span(rm, need, avoid_win=True, exclude=()):
        best = None
        for k, s in rm['S'].items():
            if k in exclude: continue
            for lo, hi in spans(s, avoid_win):
                L = hi - lo
                if L >= need and (best is None or L > best[2]): best = (k, (lo + hi) / 2, L, lo, hi)
        return best

    def put_any(rm, occ, t, w, d, avoid_win=True, exclude=(), clear=0.0, **kw):
        cands = []
        for k, s in rm['S'].items():
            if k in exclude: continue
            for lo, hi in spans(s, avoid_win):
                if hi - lo >= w: cands.append((hi - lo, k, lo, hi))
        for L, k, lo, hi in sorted(cands, reverse=True):
            for c in ((lo + hi) / 2, lo + w / 2 + 0.02, hi - w / 2 - 0.02):
                fp = try_put(rm, occ, k, t, c, w, d, clear=clear, **kw)
                if fp: return k, c
        return None

    def curtains(rm):
        for k, s in rm['S'].items():
            for a, b in s['wins']:
                if b - a < 0.9: continue
                fp, (x, z) = footprint(s, (a + b) / 2, b - a, 0.12, 0.02)
                items.append({'t': 'curtain', 'level': rm['level'], 'x': round(x, 3), 'y': LV[rm['level']], 'z': round(z, 3), 'fx': s['f'][0], 'fz': s['f'][1], 'w': round(b - a, 3), 'h': 3.35})

    def plants(rm, occ, n=2):
        x0, z0, x1, z1 = rm['box'].bounds; put = 0
        for cx, cz in ((x0 + 0.35, z0 + 0.35), (x1 - 0.35, z1 - 0.35), (x0 + 0.35, z1 - 0.35), (x1 - 0.35, z0 + 0.35)):
            if put >= n: break
            if free(rm, cx, cz, 'plant', 0.45, 0.45, 0, 1, occ, h=1.3 + 0.4 * ((cx + cz) % 1)): put += 1

    def opposite(k): return {'x0': 'x1', 'x1': 'x0', 'z0': 'z1', 'z1': 'z0'}[k]

    def room_depth(rm, k):
        x0, z0, x1, z1 = rm['box'].bounds
        return (x1 - x0) if k in ('x0', 'x1') else (z1 - z0)

    # ---------------- per room ----------------
    shared = []   # rooms drawn as one space (hall + open kitchen, hall + coffee corner, bedroom + built-in wardrobe)
    order = {'kitchen': -1, 'hall': 0, 'bed': 0, 'master': 0, 'majlis': 0, 'dining': 0}
    rooms.sort(key=lambda r: order.get(r['kind'], 1))
    for rm in rooms:
        i, kind = rm['level'], rm['kind']
        rm['S'] = sides_of(rm)
        x0, z0, x1, z1 = rm['box'].bounds; w, d = x1 - x0, z1 - z0; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        twin = next((sh for sh in shared if sh[0] == i and sh[1].intersection(rm['box']).area > 0.5 * min(sh[1].area, rm['box'].area)), None)
        if twin: occ = twin[2]
        else: occ = door_zones(rm); shared.append((i, rm['box'], occ))
        top = ceil_y(i)
        wet = kind in ('bath', 'masterbath')
        # ceilings: gypsum bulkhead + cove + downlights in rooms, flat with spots in wet rooms
        if kind != 'lift' and w >= 1.0 and d >= 1.0 and not twin:
            bx = rm['box']
            inner = bx.buffer(-0.6, join_style=2)
            if not wet and w >= 2.4 and d >= 2.4 and not inner.is_empty:
                add('ceilings', i, 'gypsum', bx.difference(inner), top - 0.38, top)
                add('ceilings', i, 'cove', inner.buffer(0.04, join_style=2).difference(inner), top - 0.30, top - 0.28)
                ring = bx.buffer(-0.3, join_style=2).boundary
                n = max(4, int(ring.length / 1.3))
                for k in range(n):
                    add('ceilings', i, 'lamp', ring.interpolate(k / n, normalized=True).buffer(0.05, resolution=8), top - 0.385, top - 0.38)
            else:
                add('ceilings', i, 'gypsum', bx, top - 0.30, top)
                for k in range(max(1, int(max(w, d) / 1.2))):
                    t = (k + 0.5) / max(1, int(max(w, d) / 1.2))
                    px, pz = (x0 + w * t, cz) if w >= d else (cx, z0 + d * t)
                    add('ceilings', i, 'lamp', Point(px, pz).buffer(0.05, resolution=8), top - 0.305, top - 0.30)
            lights.append([round(cx, 2), round(top - (0.9 if not wet else 0.5), 2), round(cz, 2)])
        if kind in ('bed', 'master', 'driver', 'maid'):
            single = kind in ('driver', 'maid')
            bw, bd = (1.0, 2.0) if single else ((2.0, 2.15) if kind == 'master' else (1.8, 2.05))
            if single and min(w, d) < 2.3: bw = 0.9
            placed = None
            for avoid in (True, False):
                cands = []
                for k, s in rm['S'].items():
                    if room_depth(rm, k) < bd + (0.6 if not single else 0.05): continue
                    for lo, hi in spans(s, avoid):
                        if hi - lo >= bw + (1.0 if not single else 0.1): cands.append((hi - lo, k, lo, hi))
                for L, k, lo, hi in sorted(cands, reverse=True):
                    cs = [min(max((rm['S'][k]['lo'] + rm['S'][k]['hi']) / 2, lo + bw / 2 + 0.5), hi - bw / 2 - 0.5)] if not single else [lo + bw / 2 + 0.05, hi - bw / 2 - 0.05]
                    for c in cs:
                        if try_put(rm, occ, k, 'bed', c, bw, bd):
                            placed = (k, c); break
                    if placed: break
                if placed: break
            if placed:
                k, c = placed
                for sgn in (-1, 1):
                    try_put(rm, occ, k, 'night', c + sgn * (bw / 2 + 0.3), 0.48, 0.42)
                ok = opposite(k)
                if room_depth(rm, k) >= bd + 1.4 and not single:
                    sp = best_span(rm, 1.8, True, exclude=[s for s in rm['S'] if s != ok])
                    if sp: try_put(rm, occ, ok, 'tvwall', sp[1], min(2.4, sp[2] - 0.1), 0.45, clear=0.0, h=2.6)
                # rug under the lower 2/3 of the bed
                s = rm['S'][k]; fp, (rx, rz) = footprint(s, c, bw + 1.0, 1.9, bd * 0.45)
                if rm['box'].contains(fp): items.append({'t': 'rug', 'level': i, 'x': round(rx, 3), 'y': LV[i], 'z': round(rz, 3), 'fx': 0, 'fz': 1, 'w': round(fp.bounds[2] - fp.bounds[0], 3), 'd': round(fp.bounds[3] - fp.bounds[1], 3)})
            for ww in ((1.2, 0.9) if single else (3.0, 2.4, 1.8, 1.2)):
                if put_any(rm, occ, 'wardrobe', ww, 0.6, True, clear=0.5, h=2.5): break
            if kind == 'master':
                sp = best_span(rm, 1.8, False)
                if sp:
                    s = rm['S'][sp[0]]
                    try_put(rm, occ, sp[0], 'armchair', sp[1] - 0.55, 0.8, 0.85, off=0.05)
                    try_put(rm, occ, sp[0], 'side', sp[1] + 0.15, 0.5, 0.5, off=0.1)
                    try_put(rm, occ, sp[0], 'armchair', sp[1] + 0.85, 0.8, 0.85, off=0.05)
            elif not single:
                put_any(rm, occ, 'desk', 1.2, 0.6, True, clear=0.3)
            curtains(rm); plants(rm, occ, 1)
        elif kind in ('hall', 'majlis'):
            if kind == 'hall':
                sp = best_span(rm, 2.0, True)
                if sp:
                    k = sp[0]; dep = room_depth(rm, k)
                    try_put(rm, occ, k, 'tvwall', sp[1], min(3.2, sp[2] - 0.1), 0.45, h=2.7)
                    dist = min(dep - 1.0, 3.6)
                    sw = min(2.6, sp[2] - 0.2)
                    try_put(rm, occ, k, 'coffee', sp[1], 1.2, 0.7, off=dist - 2.05)
                    try_put(rm, occ, k, 'sofa', sp[1], sw, 0.95, off=dist - 0.95 + 0.0, flip=True)
                    fp, (rx, rz) = footprint(rm['S'][k], sp[1], sw + 0.6, 2.6, dist - 2.3)
                    if rm['box'].contains(fp): items.append({'t': 'rug', 'level': i, 'x': round(rx, 3), 'y': LV[i], 'z': round(rz, 3), 'fx': 0, 'fz': 1, 'w': round((fp.bounds[2] - fp.bounds[0]), 3), 'd': round(fp.bounds[3] - fp.bounds[1], 3)})
                    # armchairs facing the centre from the sides
                    s = rm['S'][k]; f = s['f']
                    for sgn in (-1, 1):
                        ax = sp[1] + sgn * (sw / 2 + 0.55)
                        fp, (px, pz) = footprint(s, ax, 0.85, 0.8, dist - 1.6)
                        if s['axis'] == 'z': free(rm, px, pz, 'armchair', 0.8, 0.85, 0, -sgn, occ)
                        else: free(rm, px, pz, 'armchair', 0.8, 0.85, -sgn, 0, occ)
                # flip: sofas placed by try_put face away from the side; turn the hall sofa to face the TV
                for it in items:
                    if it.get('flip'): it['fx'], it['fz'] = -it['fx'], -it['fz']; it.pop('flip')
            else:
                # Saudi majlis: seating along every wall, side tables in the gaps, coffee tables in front
                for k, s in rm['S'].items():
                    for lo, hi in spans(s, False, pad=0.2):
                        L = hi - lo
                        if L < 1.4: continue
                        n = max(1, math.ceil(L / 3.2)); seg = L / n
                        for j in range(n):
                            c = lo + seg * (j + 0.5)
                            try_put(rm, occ, k, 'sofa', c, seg - 0.6 if n > 1 else seg - 0.1, 0.9)
                            if n > 1 and j < n - 1: try_put(rm, occ, k, 'side', lo + seg * (j + 1), 0.45, 0.45, off=0.2)
                cw = max(1.0, (w if w >= d else d) - 3.4)
                free(rm, cx, cz, 'rug', w - 2.2, d - 2.2, 0, 1, [])
                free(rm, cx, cz, 'coffee', 0.7 if d >= w else cw, cw if d >= w else 0.7, 0, 1, occ)
            curtains(rm); plants(rm, occ, 3)
        elif kind == 'mashab':
            sp = best_span(rm, 1.8, True)
            if sp: try_put(rm, occ, sp[0], 'fireplace', sp[1], 1.6, 0.45)
            for k, s in rm['S'].items():
                for lo, hi in spans(s, False, pad=0.15):
                    if hi - lo >= 1.2: try_put(rm, occ, k, 'jalsa', (lo + hi) / 2, hi - lo - 0.05, 0.75)
            free(rm, cx, cz, 'rug', w - 1.8, d - 1.8, 0, 1, [])
            free(rm, cx, cz, 'coffee', 1.0, 0.6, 0, 1, occ)
            curtains(rm)
        elif kind == 'dining':
            L = max(w, d); tw = max(1.6, min(3.4, L - 2.0)); td = 1.05 if min(w, d) >= 3.0 else 0.9
            fx, fz = (1, 0) if d >= w else (0, 1)   # table length along the long side
            free(rm, cx, cz, 'dining', tw, td, fx, fz, occ)
            occ.append(box(cx - (td / 2 + 0.75 if fx else tw / 2 + 0.75), cz - (tw / 2 + 0.75 if fx else td / 2 + 0.75), cx + (td / 2 + 0.75 if fx else tw / 2 + 0.75), cz + (tw / 2 + 0.75 if fx else td / 2 + 0.75)))
            sp = best_span(rm, 1.4, True)
            if sp: try_put(rm, occ, sp[0], 'sideboard', sp[1], min(2.2, sp[2] - 0.2), 0.45)
            for off in (-tw / 4, tw / 4):
                items.append({'t': 'pendant', 'level': i, 'x': round(cx + (0 if fx else off), 3), 'y': round(ceil_y(i) - 0.38, 3), 'z': round(cz + (off if fx else 0), 3), 'h': 0.9, 'r': 0.22})
            curtains(rm); plants(rm, occ, 2)
        elif kind == 'coffee':
            sp = best_span(rm, 1.6, True)
            if sp: try_put(rm, occ, sp[0], 'coffeebar', sp[1], min(2.4, sp[2] - 0.1), 0.62)
        elif kind == 'kitchen':
            fx_ = [f for f in FIXTURES if f['level'] == i and rm['box'].buffer(0.4).contains(Point(f['x'], f['z']))]
            runs = []
            for k, s in rm['S'].items():
                for lo, hi in spans(s, False, pad=0.1):
                    if hi - lo >= 0.9: runs.append((hi - lo, k, lo, hi))
            runs.sort(reverse=True); runs = runs[:3]
            lab = next((l for l in LABELS if l['level'] == i and l['kind'] == 'kitchen' and rm['box'].contains(Point(l['x'], l['z']))), None)
            others = [l for l in LABELS if l['level'] == i and l['kind'] != 'kitchen' and rm['box'].contains(Point(l['x'], l['z']))]
            if lab and others:   # open kitchen in a hall: only the walls on the kitchen's side
                def dist_run(r):
                    s_ = rm['S'][r[1]]; a = (r[2] + r[3]) / 2
                    p = (s_['pos'], a) if s_['axis'] == 'z' else (a, s_['pos'])
                    return math.dist(p, (lab['x'], lab['z']))
                runs = sorted(runs, key=dist_run)[:2]
            fridge_done = False
            for L, k, lo, hi in runs:
                s = rm['S'][k]
                if not fridge_done and L >= 2.4:
                    try_put(rm, occ, k, 'tall', hi - 0.46, 0.9, 0.65, fridge=True); fridge_done = True; hi -= 0.92
                    try_put(rm, occ, k, 'tall', hi - 0.31, 0.6, 0.65, fridge=False); hi -= 0.62
                L = hi - lo
                if L < 0.6: continue
                c = (lo + hi) / 2
                sink = cook = None
                for f in fx_:
                    a = f['z'] if s['axis'] == 'z' else f['x']; p = f['x'] if s['axis'] == 'z' else f['z']
                    if abs(p - s['pos']) < 1.0 and lo + 0.3 < a < hi - 0.3:
                        if f['type'] == 'sink': sink = a
                        if f['type'] == 'cooker': cook = a
                # a default sink/cooker on the two longest runs
                if runs and k == runs[0][1] and sink is None and cook is None: cook = c
                if len(runs) > 1 and k == runs[1][1] and sink is None: sink = c
                loc = lambda a: None if a is None else round(-(a - c) if (s['f'][0] == 1 or s['f'][1] == -1) else (a - c), 3)
                if try_put(rm, occ, k, 'kbase', c, L, 0.62, sink=loc(sink), cook=loc(cook)):
                    # wall cabinets above solid wall only
                    for ulo, uhi in spans(s, True, pad=0.1):
                        a, b = max(ulo, lo), min(uhi, hi)
                        if b - a >= 0.6:
                            fp, (ux, uz) = footprint(s, (a + b) / 2, b - a, 0.36)
                            items.append({'t': 'kupper', 'level': i, 'x': round(ux, 3), 'y': LV[i], 'z': round(uz, 3), 'fx': s['f'][0], 'fz': s['f'][1], 'w': round(b - a, 3)})
                    if cook is not None:
                        fp, (hx, hz) = footprint(s, cook, 0.9, 0.5)
                        items.append({'t': 'hood', 'level': i, 'x': round(hx, 3), 'y': LV[i], 'z': round(hz, 3), 'fx': s['f'][0], 'fz': s['f'][1]})
            if min(w, d) >= 3.9:
                iw, idp = min(2.4, max(w, d) - 2.6), 0.95
                free(rm, cx, cz, 'island', iw, idp, *((1, 0) if d >= w else (0, 1)), occ)
            curtains(rm)
        elif kind == 'laundry':
            sp = best_span(rm, 1.4, False)
            if sp:
                k, c = sp[0], sp[3] + 0.35
                try_put(rm, occ, k, 'washer', c, 0.6, 0.6); try_put(rm, occ, k, 'washer', c + 0.65, 0.6, 0.6)
                if sp[4] - (c + 1.0) > 0.6: try_put(rm, occ, k, 'kbase', (c + 0.98 + sp[4]) / 2, sp[4] - c - 0.98, 0.62)
            sp = best_span(rm, 1.0, True)
            if sp: try_put(rm, occ, sp[0], 'shelves', sp[1], min(2.4, sp[2] - 0.1), 0.45, h=2.2)
        elif kind == 'storage':
            for k, s in rm['S'].items():
                for lo, hi in spans(s, True):
                    if hi - lo >= 0.9: try_put(rm, occ, k, 'shelves', (lo + hi) / 2, min(hi - lo - 0.05, 3.0), 0.45, h=2.2)
        elif kind in ('dressing', 'wardrobe'):
            for k, s in rm['S'].items():
                for lo, hi in spans(s, True):
                    if hi - lo >= 1.0: try_put(rm, occ, k, 'wardrobe', (lo + hi) / 2, min(hi - lo - 0.05, 4.0), 0.6, h=2.5)
            if min(w, d) >= 3.2: free(rm, cx, cz, 'sideboard', 1.6, 0.6, 0, 1, occ)
            curtains(rm)
        elif wet:
            # wall tiles to 2.40 m and a clean flat ceiling
            add('walls_int', i, 'wall_tiles', rm['box'].difference(rm['box'].buffer(-0.012, join_style=2)), LV[i], LV[i] + 2.4)
            tl = [f for f in FIXTURES if f['level'] == i and f['type'] == 'toilet' and rm['box'].buffer(0.3).contains(Point(f['x'], f['z']))]
            # toilet: on the detected spot, back to the nearest wall; otherwise opposite the door
            put = False
            for f in tl[:1]:
                k = min(rm['S'], key=lambda q: abs((f['x'] if rm['S'][q]['axis'] == 'z' else f['z']) - rm['S'][q]['pos']))
                a = f['z'] if rm['S'][k]['axis'] == 'z' else f['x']
                put = bool(try_put(rm, occ, k, 'toilet', a, 0.42, 0.68))
            if not put:
                sp = best_span(rm, 0.8, False)
                if sp: try_put(rm, occ, sp[0], 'toilet', sp[3] + 0.4, 0.42, 0.68)
            for vw in ((1.6, 1.2, 0.9) if kind == 'masterbath' else (1.0, 0.8, 0.6)):
                if put_any(rm, occ, 'vanity', vw, 0.52, False): break
            # shower in the corner furthest from the door, bathtub in the master bath
            if min(w, d) >= 1.5:
                dz = [z.centroid for z in door_zones(rm)]
                corners = [(x0 + 0.5, z0 + 0.5), (x0 + 0.5, z1 - 0.5), (x1 - 0.5, z0 + 0.5), (x1 - 0.5, z1 - 0.5)]
                corners.sort(key=lambda p: -min([math.dist(p, (q.x, q.y)) for q in dz] or [9]))
                for px, pz in corners:
                    sw = 0.95
                    fxx, fzz = (1, 0) if abs(px - x0) < 0.6 else (-1, 0)
                    if free(rm, px + fxx * (sw / 2 - 0.5), pz, 'shower', sw, sw, fxx, fzz, occ): break
            if kind == 'masterbath':
                sp = best_span(rm, 1.75, False)
                if sp: try_put(rm, occ, sp[0], 'bathtub', sp[1], 1.7, 0.8)
            put_any(rm, occ, 'towel', 0.6, 0.08, True)
        elif kind == 'lift':
            s = rm['S']['x1']
            items.append({'t': 'elevator', 'level': i, 'x': round(x1 + 0.12, 3), 'y': LV[i], 'z': round(cz, 3), 'fx': 1, 'fz': 0, 'w': 1.0})
    print('rooms', len(rooms), {k: sum(1 for r in rooms if r['kind'] == k) for k in sorted({r['kind'] for r in rooms})}, 'items', len(items))
    return items, lights, rooms


def nearest_inside(reg, x, z):
    if reg.contains(Point(x, z)): return x, z
    p = reg.exterior.interpolate(reg.exterior.project(Point(x, z)))
    c = reg.centroid
    return p.x + (c.x - p.x) * 0.1, p.y + (c.y - p.y) * 0.1
