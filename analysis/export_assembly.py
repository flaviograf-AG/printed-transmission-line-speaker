"""export_assembly.py - write the parts of tl_v2.blend where they sit in the finished speaker: each part as its own file,
and all of them together in one file.

Run headless, from the project folder (reads the .blend, writes assembly_tl_v2/*, changes nothing else):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/export_assembly.py

Coordinates are the model's own: X to the right seen from the front, Y from the waveguide's mouth to the rear, Z up from the
underside of the floor; millimetres in the STL files, metres in the GLB (the glTF standard asks for metres).
  parts/TL2_<Part>.stl        one part, full detail, in its place in the speaker (load all five and they fit together)
  TL2_Assembly.stl            all five parts in one file, full detail
  TL2_Assembly_preview.stl    the same, with fewer triangles, small enough for GitHub's built-in 3D viewer
  TL2_Assembly.glb            all five parts in one file as named, coloured objects that can be switched on and off
To PRINT, use the files in print_tl_v2/: those are turned the way they print.

Prior art checked: Blender's own STL and glTF exporters and its Decimate modifier do all the work.
"""
import bpy, bmesh, os
from mathutils import Matrix

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'assembly_tl_v2')
os.makedirs(os.path.join(OUT, 'parts'), exist_ok=True)
PARTS = {'TL2_Head': (0.80, 0.79, 0.76, 1), 'TL2_Body': (0.36, 0.45, 0.52, 1), 'TL2_RearCap': (0.70, 0.55, 0.36, 1),
         'TL2_Guard': (0.85, 0.48, 0.10, 1), 'TL2_Ring': (0.80, 0.79, 0.76, 1)}
PREVIEW_MB = 9.0                 # GitHub's viewer takes STL files up to 10 MB
sc = bpy.context.scene


def select(obs):
    for o in sc.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def stl(obs, path, modifiers=False):
    select(obs)
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0, ascii_format=False,
                          forward_axis='Y', up_axis='Z', use_scene_unit=False, apply_modifiers=modifiers)
    print('STL %s  %.1f MB' % (os.path.relpath(path, HERE), os.path.getsize(path) / 1e6))


paint = bpy.data.materials.new('ornament')          # the engraved grooves, shown as if filled with black paint
paint.use_nodes = True
paint.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.02, 0.02, 0.02, 1)
copies = []
for name, colour in PARTS.items():
    me = bpy.data.objects[name].data.copy(); me.name = name + '_mesh'
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name + '_asm', me); sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name); mat.diffuse_color = colour
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = colour; bsdf.inputs['Roughness'].default_value = 0.6
    slots = [m.name if m else '' for m in me.materials]
    grooves = [p.index for p in me.polygons if 'groove' in slots and slots[p.material_index] == 'groove']
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons:
        p.material_index = 0
    if grooves:
        me.materials.append(paint)
        for i in grooves:
            me.polygons[i].material_index = 1
    copies.append(ob)
    stl([ob], os.path.join(OUT, 'parts', name + '.stl'))
stl(copies, os.path.join(OUT, 'TL2_Assembly.stl'))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in copies)
ratio = min(1.0, PREVIEW_MB * 1e6 / 50.0 / tris)      # a binary STL takes 50 bytes a triangle
for o in copies:
    m = o.modifiers.new('fewer', 'DECIMATE'); m.ratio = ratio
stl(copies, os.path.join(OUT, 'TL2_Assembly_preview.stl'), modifiers=True)
for o in copies:
    o.modifiers.clear()

for o, name in zip(copies, PARTS):
    src = bpy.data.objects[name]; src.name = name + '_src'; o.name = name
    o.matrix_world = Matrix.Scale(0.001, 4)
select(copies)
path = os.path.join(OUT, 'TL2_Assembly.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                          export_normals=False, export_texcoords=False)   # flat shading is worked out by the viewer; halves the file
print('GLB %s  %.1f MB' % (os.path.relpath(path, HERE), os.path.getsize(path) / 1e6))
