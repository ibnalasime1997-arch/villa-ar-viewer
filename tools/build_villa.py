# Turns plan.json (walls/openings/footprints per level, metres) into a list of extruded prisms
# for the 3D villa. Heights and a few elements are assumptions (marked ASSUMED) because the
# PDF has floor plans only (no elevations or sections).
import json, sys, math
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
P = json.load(open(sys.argv[1]))
LV = [0.45, 4.29, 8.13]          # finished floor levels from the plan's level table
TOP = 11.60                      # roof slab top (section A-A), parapet to +12.00
SLAB = 0.30                      # slab thickness (sections: 3.54 clear + 0.30 = 3.84)
PLOT = (22.0, 32.56)
out = []
def rnd(cs): return [[round(x, 3), round(y, 3)] for x, y in cs]
def add(layer, level, mat, geom, y0, y1, name=None):
    if geom.is_empty: return
    gs = list(geom.geoms) if hasattr(geom, 'geoms') else [geom]
    for g in gs:
        if g.geom_type != 'Polygon' or g.area < 0.003: continue
        out.append({'layer': layer, 'level': level, 'mat': mat, 'y0': round(y0, 3), 'y1': round(y1, 3),
                    'outer': rnd(g.exterior.coords), 'holes': [rnd(h.coords) for h in g.interiors]})
def rect(x0, z0, x1, z1): return box(min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))

# voids / stair holes in the slab ABOVE each level (from the plan: orange X marks and stairs)
stair01 = rect(7.4, 4.65, 12.03, 7.3)    # GF->FF stair opening (three flights around a well)
stair12 = rect(2.1, 15.5, 6.7, 17.9)     # FF->2F stair
void_hall = rect(9.3, 9.9, 13.8, 14.4)   # double-height void over the family hall
holes_above = {0: unary_union([stair01, void_hall]), 1: stair12, 2: Polygon()}

foot = []
for i, L in enumerate(P['levels']):
    walls = unary_union([Polygon(w['outer'], w['holes']).buffer(0) for w in L['walls']])
    # drop filled areas that are not walls (e.g. hatched light-well on 2F): pieces thicker than 0.6 m
    keep = []
    for g in (walls.geoms if hasattr(walls, 'geoms') else [walls]):
        if g.buffer(-0.3).is_empty: keep.append(g)
        else:
            thin = g.difference(g.buffer(-0.3).buffer(0.3))
            keep.append(thin)
    walls = unary_union(keep)
    fp = unary_union([Polygon(f) for f in L['footprint']])
    fp = fp.intersection(rect(0, 0, *PLOT))
    if i == 0: fp = fp.difference(rect(8.8, 28.6, 16, 33)).union(rect(8.3, 26.5, 12.2, 29.0))  # trim porch triangle
    foot.append(fp)
    y0 = LV[i]; y1 = (LV[i + 1] if i < 2 else TOP) - SLAB
    ring = fp.boundary.buffer(0.45)
    ext = walls.intersection(ring); intw = walls.difference(ring)
    add('walls_ext', i, 'stone_ext', ext, y0, y1)
    add('walls_int', i, 'plaster_int', intw, y0, y1)
    for o in L['openings']:
        a, b = o['a'], o['b']; t = max(o['t'], 0.2)
        D = math.dist(a, b)
        gap = LineString([a, b]).buffer(t / 2, cap_style=2)
        lay = 'walls_ext' if ring.contains(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) else 'walls_int'
        mat = 'stone_ext' if lay == 'walls_ext' else 'plaster_int'
        if o['kind'] == 'window':
            # window schedule: W1-W5 sill 0.40 height 2.90; W6/W7 (0.60-0.90 wide) sill 1.80 height 1.10
            sill, head = (1.8, 2.9) if D < 1.0 else (0.4, 3.3)
            add(lay, i, mat, gap, y0, y0 + sill)
            add(lay, i, mat, gap, y0 + head, y1)
            g = LineString([a, b]).buffer(0.02, cap_style=2)
            add('windows', i, 'glass', g, y0 + sill, y0 + head)
            fr = LineString([a, b]).buffer(0.07, cap_style=2)
            add('windows', i, 'alu', fr, y0 + sill, y0 + sill + 0.06)
            add('windows', i, 'alu', fr, y0 + head - 0.06, y0 + head)
            add('windows', i, 'alu', fr, y0 + sill + (head - sill) * 0.62, y0 + sill + (head - sill) * 0.62 + 0.05)
            n = max(1, round(D / 1.0))
            for k in range(1, n):
                m = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
                add('windows', i, 'alu', Point(m).buffer(0.035, cap_style=3), y0 + sill, y0 + head)
        else:
            head = (2.6 if D >= 0.95 else 2.2) if o['kind'] == 'door' else 3.3   # door schedule
            add(lay, i, mat, gap, y0 + head, y1)
            if o['kind'] == 'door':
                # door leaf drawn open (perpendicular to the wall, hinged at end a), ASSUMED swing side
                ux, uz = (b[0] - a[0]) / D, (b[1] - a[1]) / D
                nx, nz = -uz, ux
                h0 = (a[0] + ux * 0.05 + nx * t / 2, a[1] + uz * 0.05 + nz * t / 2)
                h1 = (h0[0] + nx * (D - 0.1), h0[1] + nz * (D - 0.1))
                add('doors', i, 'wood', LineString([h0, h1]).buffer(0.025, cap_style=2), y0, y0 + head - 0.02)
                add('doors', i, 'alu', gap.buffer(0.01), y0 + head - 0.05, y0 + head)
    # floor finish
    add('floors', i, 'tiles', fp.difference(holes_above.get(i - 1, Polygon())), y0 - 0.02, y0)
# slabs
add('structure', 0, 'stone', foot[0], 0.0, LV[0] - 0.02)                              # raised ground slab / plinth
add('structure', 1, 'plaster_ext', foot[1].difference(holes_above[0]), LV[1] - SLAB, LV[1] - 0.02)
add('structure', 2, 'plaster_ext', foot[2].difference(holes_above[1]), LV[2] - SLAB, LV[2] - 0.02)
# FF roof terraces: FF footprint not covered by 2F (sits at +8.13), plus parapets
terr = foot[1].difference(foot[2])
add('roof', 2, 'plaster_ext', foot[1].difference(foot[2]).difference(holes_above[1]), LV[2] - SLAB, LV[2] - 0.02)
add('roof', 2, 'roof_tiles', terr, LV[2] - 0.02, LV[2])
par1 = foot[1].difference(foot[1].buffer(-0.2, join_style=2)).difference(foot[2].buffer(0.05))
add('roof', 2, 'plaster_ext', par1, LV[2], LV[2] + 1.8)                                  # terrace parapet 1.80 (section A-A)
add('roof', 3, 'plaster_ext', foot[2], TOP - SLAB, TOP)
add('roof', 3, 'plaster_ext', foot[2].difference(foot[2].buffer(-0.2, join_style=2)), TOP, TOP + 0.4)
# GF areas not covered by the FF get a roof at +4.29 (e.g. majlis/kitchen wings)
gf_only = foot[0].difference(foot[1]).difference(rect(6.0, 0, 12.0, 4.3))               # leave the courtyard open
add('roof', 1, 'plaster_ext', gf_only.buffer(-0.01), LV[1] - SLAB, LV[1] - 0.02)
add('roof', 1, 'plaster_ext', gf_only.difference(gf_only.buffer(-0.2, join_style=2)), LV[1] - 0.02, LV[1] + 0.4)

# stairs (prisms per step)
def ustair(x0, x1, z0, z1, ybase, rise_total, landing_west=True):
    n = 22; r = rise_total / n; half = n // 2
    land = 1.2; tread = (x1 - x0 - land) / half
    zm = (z0 + z1) / 2
    for k in range(half):            # flight 1: north half, from east to west
        xa = x1 - k * tread
        add('stairs', 0 if ybase < 1 else 1, 'stone', rect(xa - tread, z0, xa, zm - 0.05), ybase, ybase + (k + 1) * r)
    add('stairs', 0 if ybase < 1 else 1, 'stone', rect(x0, z0, x0 + land, z1), ybase + half * r - 0.2, ybase + half * r)
    for k in range(half):            # flight 2: south half, from west to east
        xa = x0 + land + k * tread
        add('stairs', 0 if ybase < 1 else 1, 'stone', rect(xa, zm + 0.05, xa + tread, z1), ybase + (half + k + 1) * r - 0.2, ybase + (half + k + 1) * r)
# GF -> FF: three flights around an open well (as drawn on the GF/FF plans):
# F1 up the south side from the hall (Z 8.3 -> 5.8), F2 along the east side (X 10.95 -> 8.48), F3 down the north side to FF (Z 5.8 -> 7.3)
def stair3(ybase, total):
    n = 22; r = total / n; k = 0
    def step(poly, idx, thick=0.2):
        add('stairs', 0, 'stone', poly, ybase + idx * r - (thick if idx > 1 else idx * r), ybase + idx * r)
    for i in range(8):            # F1
        k += 1; z = 8.3 - i * 0.3125; step(rect(10.95, z - 0.3125, 12.03, z), k, 0.25 if i else 0)
    k += 1; step(rect(10.95, 4.65, 12.03, 5.8), k, 0.25)          # corner landing
    for i in range(7):            # F2
        k += 1; x = 10.95 - i * (2.47 / 7); step(rect(x - 2.47 / 7, 4.65, x, 5.8), k, 0.25)
    k += 1; step(rect(7.4, 4.65, 8.48, 5.8), k, 0.25)             # corner landing
    for i in range(5):            # F3
        k += 1; z = 5.8 + i * 0.3; step(rect(7.4, z, 8.48, z + 0.3), k, 0.25)
stair3(LV[0], LV[1] - LV[0])
ustair(2.2, 6.6, 15.55, 17.85, LV[1], LV[2] - LV[1])
# glass balustrades around voids on the floor above
arrivals = {id(stair01): rect(7.3, 7.1, 8.6, 7.5), id(stair12): rect(6.4, 15.4, 6.9, 18.0)}
for lvl, hole in ((1, void_hall), (1, stair01), (2, stair12)):
    edge = hole.boundary.buffer(0.03, cap_style=2).intersection(foot[lvl]).difference(arrivals.get(id(hole), Polygon()))
    add('stairs', lvl, 'glass', edge, LV[lvl], LV[lvl] + 1.05)

# site: plot ground, fences (3.00 m per plan), pool, landscaping
add('site', -1, 'paving', rect(0, 0, *PLOT), -0.02, 0.0)
add('site', -1, 'paving_dark', rect(-2, 32.56, 24, 34.8), -0.02, 0.0)                    # sidewalk
add('site', -1, 'grass', rect(18.8, 8.0, 21.8, 27.5).difference(foot[0]), 0.0, 0.03)
pool = rect(15.4, 8.6, 20.4, 12.6)
add('site', -1, 'stone', pool.buffer(0.3, join_style=2).difference(pool), 0.0, 0.35)
add('site', -1, 'water', pool, 0.0, 0.25)
fence = rect(0, 0, *PLOT).difference(rect(0.2, 0.2, PLOT[0] - 0.2, PLOT[1] - 0.2))
front_gaps = unary_union([rect(12.6, 32.0, 19.6, 33), rect(8.6, 32.0, 10.8, 33)])         # ASSUMED gate positions
add('site', -1, 'stone_ext', fence.difference(front_gaps), 0.0, 3.0)
# street gates (from the perspectives + door schedule): two wooden roll-up garage doors RUD 3.00 x 2.65, steel entrance door D01 1.20 x 2.60
for gx0, gx1 in ((12.8, 15.8), (16.4, 19.4)):
    add('doors', -1, 'wood_slats', rect(gx0, 32.3, gx1, 32.48), 0.0, 2.65)
    add('site', -1, 'stone_ext', rect(gx0, 32.36, gx1, 32.56), 2.65, 3.0)
add('site', -1, 'stone_ext', rect(15.8, 32.36, 16.4, 32.56), 0.0, 3.0)
add('site', -1, 'stone_ext', rect(19.4, 32.36, 19.6, 32.56), 0.0, 3.0)
add('site', -1, 'stone_ext', rect(12.6, 32.36, 12.8, 32.56), 0.0, 3.0)
add('doors', -1, 'steel_dark', rect(9.1, 32.34, 10.3, 32.42), 0.0, 2.6)
add('site', -1, 'stone_ext', rect(8.6, 32.36, 9.1, 32.56), 0.0, 3.0)
add('site', -1, 'stone_ext', rect(10.3, 32.36, 10.8, 32.56), 0.0, 3.0)
add('site', -1, 'stone_ext', rect(9.1, 32.36, 10.3, 32.56), 2.6, 3.0)
# ---- street in front of the plot (west, street 40 m wide per site plan; show a 12 m strip) ----
add('site', -1, 'asphalt', rect(-6, 34.8, 28, 46.0), -0.05, -0.01)
for k in range(9):
    x0 = -5 + k * 4
    add('site', -1, 'road_line', rect(x0, 40.3, x0 + 2.2, 40.45), -0.01, 0.0)
add('site', -1, 'paving_dark', rect(-6, 32.56, -2, 34.8), -0.02, 0.0)
add('site', -1, 'paving_dark', rect(24, 32.56, 28, 34.8), -0.02, 0.0)

# ---- window surrounds on the facades (protruding cream frames seen in the perspectives) ----
for i, L in enumerate(P['levels']):
    y0 = LV[i]
    fp = foot[i]
    for o in L['openings']:
        if o['kind'] != 'window': continue
        a, b = o['a'], o['b']; D = math.dist(a, b)
        if D < 1.9: continue
        ux, uz = (b[0] - a[0]) / D, (b[1] - a[1]) / D
        nx, nz = -uz, ux
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        t = max(o['t'], 0.2)
        if fp.contains(Point(mx + nx * (t / 2 + 0.3), mz + nz * (t / 2 + 0.3))):
            nx, nz = -nx, -nz
        if fp.contains(Point(mx + nx * (t / 2 + 0.3), mz + nz * (t / 2 + 0.3))): continue   # not on the outer face
        off0, off1 = t / 2, t / 2 + 0.14
        fw = 0.28
        def band(s0, s1, d0, d1):
            pts = [(a[0] + ux * s0 + nx * d0, a[1] + uz * s0 + nz * d0), (a[0] + ux * s1 + nx * d0, a[1] + uz * s1 + nz * d0),
                   (a[0] + ux * s1 + nx * d1, a[1] + uz * s1 + nz * d1), (a[0] + ux * s0 + nx * d1, a[1] + uz * s0 + nz * d1)]
            return Polygon(pts)
        sill, head = 0.4, 3.3
        add('walls_ext', i, 'trim', band(-fw, D + fw, off0, off1), y0 + head, y0 + head + fw)            # head
        add('walls_ext', i, 'trim', band(-fw, D + fw, off0, off1 + 0.06), y0 + sill - 0.12, y0 + sill)  # sill
        add('walls_ext', i, 'trim', band(-fw, 0, off0, off1), y0 + sill - 0.12, y0 + head + fw)          # sides
        add('walls_ext', i, 'trim', band(D, D + fw, off0, off1), y0 + sill - 0.12, y0 + head + fw)

# ---- furniture + ceiling lights, placed from the room labels on the plans ----
import json as _json
rooms = _json.load(open(sys.argv[3])) if len(sys.argv) > 3 else []
def free_regions(i):
    walls = unary_union([Polygon(w['outer'], w['holes']).buffer(0) for w in P['levels'][i]['walls']] +
                        [LineString([o['a'], o['b']]).buffer(max(o['t'], 0.2) / 2 + 0.02, cap_style=2) for o in P['levels'][i]['openings']])
    reg = foot[i].difference(walls.buffer(0.06))
    return list(reg.geoms) if hasattr(reg, 'geoms') else [reg]
def furn(i, mat, x0, z0, x1, z1, h0, h1):
    add('furniture', i, mat, rect(x0, z0, x1, z1), LV[i] + h0, LV[i] + h1)
def lamp(i, x, z):
    top = (LV[i + 1] if i < 2 else TOP) - SLAB
    add('furniture', i, 'lamp', Point(x, z).buffer(0.22, resolution=12), top - 0.04, top - 0.005)
def sofa(i, x0, z0, x1, z1, back):  # back: side of the backrest 'x0','x1','z0','z1'
    furn(i, 'fabric', x0, z0, x1, z1, 0, 0.42)
    d = 0.22
    bx = {'x0': (x0, z0, x0 + d, z1), 'x1': (x1 - d, z0, x1, z1), 'z0': (x0, z0, x1, z0 + d), 'z1': (x0, z1 - d, x1, z1)}[back]
    furn(i, 'fabric', *bx, 0.42, 0.85)
    if back in ('x0', 'x1'):   # arms at both ends + cushion seams
        furn(i, 'fabric', x0, z0, x1, z0 + 0.2, 0.42, 0.62); furn(i, 'fabric', x0, z1 - 0.2, x1, z1, 0.42, 0.62)
        n = max(1, int((z1 - z0 - 0.4) / 0.8))
        for k in range(1, n): zz = z0 + 0.2 + k * (z1 - z0 - 0.4) / n; furn(i, 'fabric_dark', x0 + 0.25, zz - 0.01, x1 - 0.02, zz + 0.01, 0.42, 0.47)
    else:
        furn(i, 'fabric', x0, z0, x0 + 0.2, z1, 0.42, 0.62); furn(i, 'fabric', x1 - 0.2, z0, x1, z1, 0.42, 0.62)
        n = max(1, int((x1 - x0 - 0.4) / 0.8))
        for k in range(1, n): xx = x0 + 0.2 + k * (x1 - x0 - 0.4) / n; furn(i, 'fabric_dark', xx - 0.01, z0 + 0.02, xx + 0.01, z1 - 0.25, 0.42, 0.47)
placed = []
lights = []
for rm in rooms:
    i, kind, X, Z = rm['level'], rm['kind'], rm['x'], rm['z']
    reg = next((r for r in free_regions(i) if r.contains(Point(X, Z))), None)
    if reg is None:
        print('skip room', rm); continue
    if any(void_hall.intersects(reg) and i == 1 for _ in [0]): pass
    x0, z0, x1, z1 = reg.bounds
    # shrink to the largest axis box around the label that stays inside the region
    bx = box(X - 0.1, Z - 0.1, X + 0.1, Z + 0.1)
    for _ in range(60):
        grown = False
        for dx0, dz0, dx1, dz1 in ((-0.1, 0, 0, 0), (0, -0.1, 0, 0), (0, 0, 0.1, 0), (0, 0, 0, 0.1)):
            c = box(bx.bounds[0] + dx0, bx.bounds[1] + dz0, bx.bounds[2] + dx1, bx.bounds[3] + dz1)
            cb = c.bounds
            if cb[2] - cb[0] > 6.5 or cb[3] - cb[1] > 6.5: continue
            if reg.buffer(0.01).contains(c) and not c.intersects(holes_above.get(i - 1, Polygon())) and not c.intersects(stair01 if i == 0 else Polygon()): bx = c; grown = True
        if not grown: break
    x0, z0, x1, z1 = bx.bounds; w, d = x1 - x0, z1 - z0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if w < 2.0 or d < 2.0:
        print('small', rm, round(w, 1), round(d, 1)); continue
    lights.append([round(cx, 2), round((LV[i + 1] if i < 2 else TOP) - SLAB - 0.6, 2), round(cz, 2)])
    # gypsum drop ceiling: perimeter bulkhead with a cove light and downlights
    top = (LV[i + 1] if i < 2 else TOP) - SLAB
    inner = bx.buffer(-0.6, join_style=2)
    if not inner.is_empty and i < 2 or (i == 2 and not inner.is_empty):
        add('ceilings', i, 'gypsum', bx.difference(inner), top - 0.38, top)
        add('ceilings', i, 'gypsum', inner.boundary.buffer(0.05, cap_style=2, join_style=2).intersection(bx.difference(inner)), top - 0.30, top - 0.29)
        add('ceilings', i, 'cove', inner.buffer(0.04, join_style=2).difference(inner), top - 0.30, top - 0.28)
        ring = bx.buffer(-0.3, join_style=2).boundary
        n = max(4, int(ring.length / 1.4))
        for k in range(n):
            pnt = ring.interpolate(k / n, normalized=True)
            add('ceilings', i, 'lamp', pnt.buffer(0.06, resolution=8), top - 0.385, top - 0.38)
        if inner.area > 4: add('ceilings', i, 'lamp', Point(cx, cz).buffer(0.25, resolution=16), top - 0.02, top - 0.005)
    else:
        lamp(i, cx, cz)
    m = 0.15
    if kind == 'bed':
        # bed head against the longer side's wall
        if w >= d:
            furn(i, 'furn_wood', x0 + m, cz - 1.0, x0 + m + 0.08, cz + 1.0, 0, 1.1)               # headboard
            furn(i, 'fabric', x0 + m + 0.08, cz - 0.9, x0 + m + 2.1, cz + 0.9, 0, 0.55)            # mattress
            furn(i, 'furn_wood', x0 + m, cz - 1.55, x0 + m + 0.45, cz - 1.1, 0, 0.5)              # side tables
            furn(i, 'furn_wood', x0 + m, cz + 1.1, x0 + m + 0.45, cz + 1.55, 0, 0.5)
            if w > 3.6: furn(i, 'furn_wood', x1 - 0.6 - m, z0 + m, x1 - m, min(z1 - m, z0 + m + 2.4), 0, 2.4)   # wardrobe
        else:
            furn(i, 'furn_wood', cx - 1.0, z0 + m, cx + 1.0, z0 + m + 0.08, 0, 1.1)
            furn(i, 'fabric', cx - 0.9, z0 + m + 0.08, cx + 0.9, z0 + m + 2.1, 0, 0.55)
            furn(i, 'furn_wood', cx - 1.55, z0 + m, cx - 1.1, z0 + m + 0.45, 0, 0.5)
            furn(i, 'furn_wood', cx + 1.1, z0 + m, cx + 1.55, z0 + m + 0.45, 0, 0.5)
            if d > 3.6: furn(i, 'furn_wood', x0 + m, z1 - 0.6 - m, min(x1 - m, x0 + m + 2.4), z1 - m, 0, 2.4)
    elif kind in ('majlis', 'hall'):
        furn(i, 'fabric_dark', cx - w * 0.3, cz - d * 0.3, cx + w * 0.3, cz + d * 0.3, 0, 0.012)                   # rug
        sofa(i, x0 + m, z0 + m + 0.9, x0 + m + 0.85, z1 - m - 0.9, 'x0')
        sofa(i, x1 - m - 0.85, z0 + m + 0.9, x1 - m, z1 - m - 0.9, 'x1')
        if kind == 'majlis': sofa(i, x0 + m + 0.9, z1 - m - 0.85, x1 - m - 0.9, z1 - m, 'z1')
        else: furn(i, 'furn_wood', cx - 0.9, z0 + m, cx + 0.9, z0 + m + 0.45, 0, 0.55)                             # TV unit
        furn(i, 'furn_wood', cx - 0.6, cz - 0.4, cx + 0.6, cz + 0.4, 0, 0.42)                                    # coffee table
    elif kind == 'dining':
        furn(i, 'furn_wood', cx - 1.5, cz - 0.55, cx + 1.5, cz + 0.55, 0.72, 0.77)
        furn(i, 'furn_wood', cx - 1.3, cz - 0.4, cx + 1.3, cz + 0.4, 0, 0.72)
        for k in range(5):
            xx = cx - 1.2 + k * 0.6
            for zz, zb in ((cz - 0.95, 'z0'), (cz + 0.95, 'z1')):
                furn(i, 'fabric', xx - 0.22, zz - 0.22, xx + 0.22, zz + 0.22, 0, 0.46)
    elif kind == 'kitchen':
        furn(i, 'trim', x0 + m, z0 + m, x0 + m + 0.6, z1 - m, 0, 0.88)
        furn(i, 'stone', x0 + m, z0 + m, x0 + m + 0.62, z1 - m, 0.88, 0.92)
        furn(i, 'trim', x0 + m, z0 + m, x1 - m, z0 + m + 0.6, 0, 0.88)
        furn(i, 'stone', x0 + m, z0 + m, x1 - m, z0 + m + 0.62, 0.88, 0.92)
        if w > 3.8 and d > 3.8: furn(i, 'furn_wood', cx - 0.8, cz - 0.45, cx + 0.8, cz + 0.45, 0, 0.92)

# ---- curved louvred bay above the entrance (perspectives + FF plan arc) ----
cxb, czb, rb = 10.4, 29.0, 1.7
a0, a1 = math.atan2(29.6 - czb, 8.9 - cxb), math.atan2(29.6 - czb, 11.9 - cxb)
def sector(r0, r1, t0, t1, n=24):
    ts = [t0 + (t1 - t0) * k / n for k in range(n + 1)]
    return Polygon([(cxb + r1 * math.cos(t), czb + r1 * math.sin(t)) for t in ts] + [(cxb + r0 * math.cos(t), czb + r0 * math.sin(t)) for t in reversed(ts)])
lo, hi = (a1, a0) if a1 < a0 else (a0, a1)
y = LV[1] + 0.1
while y < LV[2] + 1.5:
    add('walls_ext', 1, 'trim', sector(rb, rb + 0.16, lo, hi), y, y + 0.05)
    y += 0.14
add('walls_ext', 1, 'trim', sector(rb - 0.05, rb + 0.22, lo, hi), LV[2] + 1.5, LV[2] + 1.8)   # cap
for t in (lo, hi):   # side fins
    add('walls_ext', 1, 'trim', Point(cxb + (rb + 0.08) * math.cos(t), czb + (rb + 0.08) * math.sin(t)).buffer(0.1, cap_style=3), LV[1], LV[2] + 1.8)

# ---- triangle vents (groups seen on the perspectives) and wall sconces ----
vents, sconces = [], []
for i, fp in enumerate(foot):
    top = (LV[i + 1] if i < 2 else TOP) + (1.8 if i == 1 else 0.4) - 0.75
    for g in (fp.geoms if hasattr(fp, 'geoms') else [fp]):
        cs = list(g.exterior.coords)
        for (x0, z0), (x1, z1) in zip(cs, cs[1:]):
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 3.5: continue
            nx, nz = (z1 - z0) / L, -(x1 - x0) / L
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            if g.contains(Point(mx + nx * 0.3, mz + nz * 0.3)): nx, nz = -nx, -nz
            if nz < 0.9: continue                      # street-facing faces only
            ux, uz = (x1 - x0) / L, (z1 - z0) / L
            k0 = min(1.6, L / 2)
            n = 4 if L > 6 else 3
            for k in range(n):
                s0 = k0 + k * 0.45
                vents.append([round(x0 + ux * s0 + nx * 0.01, 3), round(top, 3), round(z0 + uz * s0 + nz * 0.01, 3), round(nx, 3), round(nz, 3)])
for x in (8.75, 10.65, 12.45, 16.1, 19.25):
    sconces.append([x, 2.3, 32.58, 0, 1])
for x in (2.0, 6.5):
    sconces.append([x, 2.3, 32.58, 0, 1])

trees = [[20.6, z] for z in [9.3 + 1.55 * k for k in range(12)]] + [[7.0, 0.8], [9.6, 0.8], [6.9, 3.3], [10.0, 3.4], [16.0, 13.6], [19.3, 13.6]]
json.dump({'prisms': out, 'trees': trees, 'lights': lights, 'vents': vents, 'sconces': sconces, 'levels': LV, 'top': TOP, 'plot': PLOT,
           'viewpoints': [
               {'id': 'street', 'pos': [11.0, 0.0, 38.0], 'look': [11.0, 3.0, 20.0]},
               {'id': 'entrance', 'pos': [10.2, LV[0], 26.0], 'look': [10.2, LV[0] + 1.5, 18.0]},
               {'id': 'hall', 'pos': [11.5, LV[0], 16.2], 'look': [11.5, LV[0] + 2.2, 9.0]},
               {'id': 'first', 'pos': [9.5, LV[1], 18.0], 'look': [9.5, LV[1] + 1.4, 10.0]},
               {'id': 'roof', 'pos': [10.0, LV[2], 27.0], 'look': [10.0, LV[2] + 1.0, 14.0]}]},
          open(sys.argv[2], 'w'))
from collections import Counter
print(len(out), Counter(p['layer'] for p in out))
