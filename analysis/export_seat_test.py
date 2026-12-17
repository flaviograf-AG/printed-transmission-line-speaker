"""export_seat_test.py - the driver seat cut out of the head as a small ring, to try the inserts and the real driver
before the head is printed.

Run headless, from the project folder (reads the .blend, writes print_tl_v2/TL2_SeatTest.stl, changes nothing else):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/export_seat_test.py

The piece is the head's own geometry between the waveguide's first millimetres and 4 mm below the insert holes, out to
a radius of 100 mm: the seat, the ledge, the seam wall and the three keys for the ring. It prints the way the head does:
waveguide side up, no supports. The ring that goes on it is print_tl_v2/TL2_Ring.stl, written by export_stl.py.

Prior art checked: Blender's own boolean (EXACT) and STL exporter.
"""
import bpy, bmesh, os, json
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z4 = json.load(open(os.path.join(HERE, 'tl_v2_report.json')))['params']['Z4']
R, Y0, Y1 = 100.0, -135.0, -98.0
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=180, radius1=R, radius2=R, depth=Y1 - Y0,
                      matrix=Matrix.Translation((0, (Y0 + Y1) / 2, Z4)) @ Matrix.Rotation(1.5707963267948966, 4, 'X'))
me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free()
cut = bpy.data.objects.new('cutter', me); bpy.context.scene.collection.objects.link(cut)
ob = bpy.data.objects['TL2_Head'].copy(); ob.data = ob.data.copy(); ob.name = 'TL2_SeatTest'; bpy.context.scene.collection.objects.link(ob)
m = ob.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = cut; m.solver = 'EXACT'
for o in bpy.context.scene.objects:
    o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='b')
bm = bmesh.new(); bm.from_mesh(ob.data)
for v in bm.verts:
    v.co = Vector((v.co.x, v.co.z - Z4, Y1 - v.co.y))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bad = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume() / 1000.0
h = max(v.co.z for v in bm.verts); lo = min(v.co.z for v in bm.verts)
seen, shells = set(), 0
for v in bm.verts:
    if v.index not in seen:
        shells += 1; stack = [v]
        while stack:
            w = stack.pop()
            if w.index in seen:
                continue
            seen.add(w.index); stack += [e.other_vert(w) for e in w.link_edges]
bm.to_mesh(ob.data); bm.free()
path = os.path.join(HERE, 'print_tl_v2', 'TL2_SeatTest.stl')
bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0, ascii_format=False, forward_axis='Y',
                      up_axis='Z', use_scene_unit=False, apply_modifiers=False)
print('SEAT %s  dia %.0f x %.1f mm (from z %.2f)  %.0f cm3  open edges %d  shells %d  %.2f MB' % (os.path.basename(path), 2 * R, h, lo, vol, bad, shells, os.path.getsize(path) / 1e6))
if bad or shells != 1:
    raise RuntimeError('seat test piece is not one closed shell')
# picture
from mathutils import Euler
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.show_cavity = True
sc.world = bpy.data.worlds.new('w'); sc.world.color = (1, 1, 1); sc.display.shading.background_type = 'WORLD'; sc.view_settings.view_transform = 'Standard'
for o in sc.objects:
    o.hide_render = o is not ob
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.ortho_scale = 260; cd.clip_end = 5000
d = Vector((0.3, 1, -0.9)).normalized(); cam.location = Vector((0, 0, 15)) - d * 1000; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
sc.render.resolution_x, sc.render.resolution_y = 1000, 700; sc.render.filepath = os.path.join(HERE, 'docs', 'images', 'seat_test.png'); bpy.ops.render.render(write_still=True)
