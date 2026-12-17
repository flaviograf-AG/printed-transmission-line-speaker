"""section_outline.py - the speaker cut in half at X = 0, as lines, plus the bulb's inner radius along its axis
in 15 directions (degrees from straight down).
Input for analysis/padding.py.

Run headless, from the project folder (reads the .blend, writes analysis/padding/section.json):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/section_outline.py

The cut is made at X = 4 mm, just beside the ribs that stand on the centre plane. A second cut, through the driver's axis and one
of its eight screws, gives the close-up of the ring lying on the driver's frame ('rim').
"""
import bpy, bmesh, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'padding'); os.makedirs(OUT, exist_ok=True)
Z4 = json.load(open(os.path.join(HERE, 'tl_v2_report.json')))['params']['Z4']
X0 = 4.0
res = {'x': X0, 'segments': {}, 'bulb': []}
for name in ('TL2_Head', 'TL2_Body', 'TL2_RearCap', 'TL2_Ring'):
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects[name].data)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(X0, 0, 0), plane_no=(1, 0, 0),
                                 clear_inner=True, clear_outer=True)
    res['segments'][name] = [[round(c, 2) for v in e.verts for c in (v.co.y, v.co.z)] for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    bm.free()
SCREW_AZ = 150.0      # the close-up passes through this screw: one of HOLE_AZ in build_tl_v2.py (tests/test_picture_parts.py checks);
                      # 0.25 deg (0.4 mm) off its centre, because the head and ring have points on that very plane
a = math.radians(SCREW_AZ + 0.25); RAD = Vector((math.sin(a), 0, -math.cos(a))); AXIS = Vector((0, 0, Z4))
res['rim'] = {'azimuth_deg': SCREW_AZ, 'loops': {}}
for name in ('TL2_Head', 'TL2_Ring'):                # closed outlines, (Y, distance from the axis), on the screw's side of the axis
    bm = bmesh.new(); bm.from_mesh(bpy.data.objects[name].data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=AXIS, plane_no=Vector((math.cos(a), 0, math.sin(a))),
                           clear_inner=True, clear_outer=True)
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); seen, loops = set(), []
    for v0 in bm.verts:
        if v0.index in seen or len(v0.link_edges) != 2:
            continue
        loop, prev, cur = [v0.index], -1, v0
        seen.add(v0.index)
        while True:
            nxt = [e.other_vert(cur) for e in cur.link_edges if e.other_vert(cur).index != prev]
            if not nxt or nxt[0].index == v0.index or nxt[0].index in seen:
                break
            prev, cur = cur.index, nxt[0]; loop.append(cur.index); seen.add(cur.index)
        pts = [(round(bm.verts[k].co.y, 2), round((bm.verts[k].co - AXIS).dot(RAD), 2)) for k in loop]
        if len(pts) > 2 and min(q[1] for q in pts) > 0 and any(-165 < y < -95 and 50 < r < 130 for y, r in pts):
            loops.append(pts)
    res['rim']['loops'][name] = loops
    bm.free()
bm = bmesh.new(); bm.from_mesh(bpy.data.objects['TL2_Head'].data); tree = BVHTree.FromBMesh(bm); bm.free()


WALL_MIN = 4.0     # mm: thinner pieces in the bulb are passed (at 2 mm the rays stop on them; 3 and 4 mm give the same result)


def wall(y, a):
    """inner wall radius of the bulb: where a ray from the axis first enters a solid at least WALL_MIN thick. The second ray, 2.5 deg
    on, passes the hooks (the wider of the two is kept). Until 2026-12-18 this took the last but one surface the ray met, which is
    wrong where something lies beyond the wall: a screw hole inside the wall (120 and 240 deg, just behind the driver) and the
    support cones (72 and 336 deg), which the head of 2026-12-17 moved back behind the wall."""
    d = Vector((math.sin(a), 0, -math.cos(a))); o = Vector((0, y, Z4)) + d * 11.0; hits = []
    while True:
        h = tree.ray_cast(o, d, 400.0)
        if h[0] is None:
            break
        hits.append((math.hypot(h[0].x, h[0].z - Z4), h[1].dot(d) < 0)); o = h[0] + d * 0.02
    return next((r for (r, entering), (r2, leaving) in zip(hits, hits[1:]) if entering and not leaving and r2 - r >= WALL_MIN), None)


for y in range(-112, 205, 4):
    r = [[wall(float(y), math.radians(48 + 24 * k + d)) for d in (0.0, 2.5)] for k in range(15)]
    r = [None if None in q else max(q) for q in r]   # the wider of two rays: one may meet a wool holder's fin in the neck
    if all(r):                                       # one value per gap between the struts, from 48 deg in steps of 24
        res['bulb'].append([y] + [round(v, 2) for v in r])
bad = [r[0] for r in res['bulb'] if r[0] <= -48 and max(r[1:]) - min(r[1:]) > 0.5]
if bad:                                              # behind the driver the bulb is round: all fifteen directions must agree
    raise RuntimeError('bulb not round behind the driver at Y %s: a ray stopped on something other than the wall' % bad)
json.dump(res, open(os.path.join(OUT, 'section.json'), 'w'), separators=(',', ':'))
print({k: len(v) for k, v in res['segments'].items()}, {k: [len(q) for q in v] for k, v in res['rim']['loops'].items()}, res['bulb'][::6])
