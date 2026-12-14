"""export_ornament_test.py - the ring and the name cut out of the base as a small plate, to see how the engraving prints and
to try the paint before the body is printed.

Run headless, from the project folder (reads the .blend, writes print_tl_v2/TL2_OrnamentTest.stl, changes nothing else):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/export_ornament_test.py

The plate is the base's own roof, MARGIN wider than the ring all round, without the ribs below it. It prints the way the
body does: upright, standing on the edge that is nearer to the mouth. It is thin for its height, so it needs a brim.

Prior art checked: Blender's own boolean and STL exporter, as in export_seat_test.py.
"""
import bpy, bmesh, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = json.load(open(os.path.join(HERE, 'tl_v2_report.json')))
YC, RING = REP['ornament']['centre']['y'], REP['ornament']['ring']['outer_mm'] / 2
MARGIN, PLATE = 6.0, 5.8          # the roof is 6 mm thick: the ribs on its inside are left out
HALF = RING + MARGIN
sc = bpy.context.scene
body = bpy.data.objects['TL2_Body']
bm = bmesh.new(); bm.from_mesh(body.data); skin = BVHTree.FromBMesh(bm); bm.free()
bm, rows = bmesh.new(), []
n = 28
for i in range(n + 1):             # a slab that follows the roof, measured beside the ring
    y = YC - HALF + 2 * HALF * i / n
    z = skin.ray_cast(Vector((HALF - 1.0, y, REP['params']['FLOOR'] + 2 * REP['params']['BM'] + REP['params']['WALL'] + 14.0)), Vector((0, 0, -1)), 30.0)[0].z
    rows.append([bm.verts.new((x, y, z + h)) for x, h in ((-HALF, -PLATE), (HALF, -PLATE), (HALF, 3.0), (-HALF, 3.0))])
for a, b in zip(rows, rows[1:]):
    for k in range(4):
        bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free()
cut = bpy.data.objects.new('cutter', me); sc.collection.objects.link(cut)
ob = body.copy(); ob.data = body.data.copy(); ob.name = 'TL2_OrnamentTest'; sc.collection.objects.link(ob)
m = ob.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = cut; m.solver = 'MANIFOLD'
for o in sc.objects:
    o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='b')
bm = bmesh.new(); bm.from_mesh(ob.data)
zm = sum(v.co.z for v in bm.verts) / len(bm.verts)
for v in bm.verts:                 # the body's print position: the model's Y is up
    v.co = Vector((v.co.x, -(v.co.z - zm), v.co.y - (YC - HALF)))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bad = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume() / 1000.0
size = [max(v.co[k] for v in bm.verts) - min(v.co[k] for v in bm.verts) for k in range(3)]
seen, shells = set(), 0
for v in bm.verts:
    if v.index not in seen:
        shells += 1; stack = [v]
        while stack:
            w = stack.pop()
            if w.index not in seen:
                seen.add(w.index); stack += [e.other_vert(w) for e in w.link_edges]
bm.to_mesh(ob.data); bm.free()
path = os.path.join(HERE, 'print_tl_v2', 'TL2_OrnamentTest.stl')
bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0, ascii_format=False, forward_axis='Y',
                      up_axis='Z', use_scene_unit=False, apply_modifiers=False)
print('ORNAMENT TEST %.0f x %.0f x %.0f mm (X x Y x height)  %.0f cm3  open edges %d  shells %d  %.2f MB' % (*size, vol, bad, shells, os.path.getsize(path) / 1e6))
if bad or shells != 1:
    raise RuntimeError('ornament test piece is not one closed shell')
