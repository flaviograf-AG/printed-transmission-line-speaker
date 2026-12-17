"""export_stl.py - write the parts of tl_v2.blend as STL files, already turned the way they print.

Run headless, from the project folder (reads the .blend, writes print_tl_v2/*.stl, changes nothing else):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/export_stl.py

In each file Z is up as printed, the part stands on Z = 0 and is centred on X = Y = 0, units are millimetres:
  TL2_Head.stl     on its rear joint face, waveguide up
  TL2_Body.stl     on its mouth; includes the loose print film inside the mouth (see PRINT_FILM_T in build_tl_v2.py)
  TL2_RearCap.stl  on its joint face
  TL2_Guard.stl         the driver protector, on its front face (feet and their pockets up)
  TL2_GuardSpacers.stl  three discs that go under steel discs in the protector's feet (not needed with magnets there)
  TL2_MagnetTest.stl    a piece of the head round one magnet pocket, to try magnets and discs before printing the head
  TL2_Ring.stl          the ring round the driver, on its back (pockets and key slots down, ES curve up)

Prior art checked: Blender's own STL exporter (bpy.ops.wm.stl_export) does the writing; only the turning is here.
"""
import bpy, bmesh, os
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'print_tl_v2')
os.makedirs(OUT, exist_ok=True)
# model (x, y, z) -> print (x', y', z'): the model's Y axis is the print direction
UP_MINUS_Y = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))     # head: z' = -y
UP_PLUS_Y = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))      # body, cap: z' = +y
PARTS = (('TL2_Head', UP_MINUS_Y, ()), ('TL2_Body', UP_PLUS_Y, ('TL2_PrintFilm',)), ('TL2_RearCap', UP_PLUS_Y, ()),
         ('TL2_Guard', UP_PLUS_Y, ()), ('TL2_GuardSpacers', UP_PLUS_Y, ()), ('TL2_MagnetTest', UP_MINUS_Y, ()), ('TL2_Ring', UP_MINUS_Y, ()))

for name, R, extra in PARTS:
    bm = bmesh.new()
    for n in (name,) + extra:
        bm.from_mesh(bpy.data.objects[n].data)
    for v in bm.verts:
        v.co = R @ v.co
    lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
    hi = Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
    shift = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in bm.verts:
        v.co -= shift
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new('export_' + name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('export_' + name, me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + '.stl')
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0, ascii_format=False,
                          forward_axis='Y', up_axis='Z', use_scene_unit=False, apply_modifiers=False)
    size = hi - lo
    print('STL %s  %.1f x %.1f x %.1f mm (X x Y x height)  %.1f MB' % (path, size.x, size.y, size.z, os.path.getsize(path) / 1e6))
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
