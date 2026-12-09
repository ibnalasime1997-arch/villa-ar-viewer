# List the enclosed spaces of each level (footprint minus walls, door/window gaps closed)
import json, sys
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
P = json.load(open('plan.json'))
def footprint(i):
    return unary_union([Polygon(f).buffer(0) for f in P['levels'][i]['footprint']])
def regions(i):
    walls = unary_union([Polygon(w['outer'], w['holes']).buffer(0) for w in P['levels'][i]['walls']] +
                        [LineString([o['a'], o['b']]).buffer(max(o['t'], 0.2) / 2 + 0.02, cap_style=2) for o in P['levels'][i]['openings']])
    reg = footprint(i).difference(walls.buffer(0.06))
    return [g for g in (reg.geoms if hasattr(reg, 'geoms') else [reg]) if g.area > 0.6]
LABELS = json.load(open('labels.json'))
FIX = json.load(open('fixtures.json'))
if __name__ == '__main__':
    for i in range(3):
        print('LEVEL', i)
        for k, r in enumerate(sorted(regions(i), key=lambda g: -g.area)):
            labs = [l['kind'] for l in LABELS if l['level'] == i and r.contains(Point(l['x'], l['z']))]
            fx = [f['type'] for f in FIX if f['level'] == i and r.buffer(0.3).contains(Point(f['x'], f['z']))]
            b = [round(v, 1) for v in r.bounds]
            print(f'  {k:2d} area {r.area:5.1f}  bbox {b}  labels {labs}  fixtures {fx}')
