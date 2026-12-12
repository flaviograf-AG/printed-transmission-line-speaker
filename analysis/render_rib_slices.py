"""Pictures of single ribs with their lightening holes: a thin slice of each part round one rib's plane (EXACT boolean
intersect on a copy), seen square-on. Run: blender -b tl_v2.blend --python analysis/render_rib_slices.py
Writes renders_tl_v2/24_* to 25_*. The parts in the file are not changed or saved."""
import bpy, bmesh, sys, os
from mathutils import Vector
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders_tl_v2')
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'
sc.display.shading.show_cavity = True
sc.world = bpy.data.worlds.new('w'); sc.world.color = (1, 1, 1)
sc.display.shading.background_type = 'WORLD'
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 1; cd.clip_end = 20000
def box(name, lo, hi):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[i] if v.co[i] < 0 else hi[i] for i in range(3)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
def slab(src, name, x0, x1):
    ob = bpy.data.objects[src].copy(); ob.data = ob.data.copy(); ob.name = name; sc.collection.objects.link(ob)
    b = box(name + '_box', (x0, -500, -100), (x1, 500, 1000))
    m = ob.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = b; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects: o.select_set(False)
    ob.select_set(True); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(b)
    ob.color = (0.55, 0.45, 0.3, 1.0)
    return ob
def only(names):
    for o in sc.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in names
def shoot(name, x, target, scale, res=(1400, 1000)):
    sc.render.resolution_x, sc.render.resolution_y = res
    cd.type = 'ORTHO'; cd.ortho_scale = scale
    cam.location = Vector((x, target[1], target[2])); d = (Vector(target) - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
for nm, a, b in (('24_rib_holes_body_x0', -1.6, 1.6), ('24_rib_holes_body_x45', 43.4, 46.6),
                 ('24_rib_holes_body_x50', 48.4, 51.6), ('24_rib_holes_body_x91', 89.4, 92.6)):
    slab('TL2_Body', nm, a, b); only({nm}); shoot(nm, 600, (0, 60, 190), 590)
slab('TL2_Head', '25_rib_holes_head_top_rib', -1.7, 1.7); only({'25_rib_holes_head_top_rib'}); shoot('25_rib_holes_head_top_rib', 600, (0, 10, 480), 440)
print('SLABS done')
