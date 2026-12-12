"""section_outline.py - the speaker cut in half at X = 0, as lines, plus the bulb's inner radius along its axis
in 15 directions (degrees from straight down).
Input for analysis/padding.py.

Run headless, from the project folder (reads the .blend, writes analysis/padding/section.json):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/section_outline.py

The cut is made at X = 4 mm, just beside the ribs that stand on the centre plane.
"""
import bpy, bmesh, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'padding'); os.makedirs(OUT, exist_ok=True)
Z4 = json.load(open(os.path.join(HERE, 'tl_v2_report.json')))['params']['Z4']
X0 = 4.0
res = {'x': X0, 'segments': {}, 'bulb': []}
for name in ('TL2_Head', 'TL2_Body', 'TL2_RearCap'):
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects[name].data)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(X0, 0, 0), plane_no=(1, 0, 0),
                                 clear_inner=True, clear_outer=True)
    res['segments'][name] = [[round(c, 2) for v in e.verts for c in (v.co.y, v.co.z)] for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    bm.free()
bm = bmesh.new(); bm.from_mesh(bpy.data.objects['TL2_Head'].data); tree = BVHTree.FromBMesh(bm); bm.free()


def wall(y, a):
    """inner wall radius of the bulb: the last but one surface a ray from the axis meets (hoops and bars come before)"""
    d = Vector((math.sin(a), 0, -math.cos(a))); o = Vector((0, y, Z4)) + d * 11.0; hits = []
    while True:
        h = tree.ray_cast(o, d, 400.0)
        if h[0] is None:
            break
        hits.append(math.hypot(h[0].x, h[0].z - Z4)); o = h[0] + d * 0.02
    return hits[-2] if len(hits) > 1 else None


for y in range(-112, 205, 4):
    r = [[wall(float(y), math.radians(48 + 24 * k + d)) for d in (0.0, 2.5)] for k in range(15)]
    r = [None if None in q else max(q) for q in r]   # the wider of two rays: one may meet a wool holder's fin in the neck
    if all(r):                                       # one value per gap between the struts, from 48 deg in steps of 24
        res['bulb'].append([y] + [round(v, 2) for v in r])
json.dump(res, open(os.path.join(OUT, 'section.json'), 'w'), separators=(',', ':'))
print({k: len(v) for k, v in res['segments'].items()}, res['bulb'][::6])
