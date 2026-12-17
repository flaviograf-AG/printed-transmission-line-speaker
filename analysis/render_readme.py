"""render_readme.py - the pictures used in README.md and docs/: whole speaker, exploded view, parts in print position,
and the hardware places. Run:
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/render_readme.py
Writes docs/images/*.png; the .blend is not saved.

Prior art checked: Blender's own Workbench renderer.
"""
import bpy, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'docs', 'images'); os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.show_shadows = True; sh.shadow_intensity = 0.35
sc.display.render_aa = '16'
sc.world = bpy.data.worlds.new('w'); sc.world.color = (1, 1, 1); sh.background_type = 'WORLD'
sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 1; cd.clip_end = 20000
COL = {'TL2_Head': (0.80, 0.78, 0.74, 1), 'TL2_Body': (0.30, 0.42, 0.52, 1), 'TL2_RearCap': (0.72, 0.52, 0.30, 1), 'TL2_Guard': (0.90, 0.45, 0.08, 1),
       'TL2_Ring': (0.62, 0.60, 0.56, 1)}         # the ring a shade darker than the head, so it reads as its own piece
ABOVE_BASE = ('TL2_Head', 'TL2_RearCap', 'TL2_Guard', 'TL2_Ring')                     # hidden to show the base
MOVES = {'TL2_Head': (0, -60, 190), 'TL2_RearCap': (0, 260, 95), 'TL2_Guard': (0, -260, 190), 'TL2_Ring': (0, -160, 190)}
LAYOUT = ('TL2_Head', 'TL2_Body', 'TL2_RearCap', 'TL2_Guard', 'TL2_Ring')            # left to right on the bed
TURN = {'TL2_Head': Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))), 'TL2_Body': Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))),
        'TL2_RearCap': Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), 'TL2_Guard': Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))),
        'TL2_Ring': Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))}                         # the ring prints on its back, as the head
for o in sc.objects:
    if o.type == 'MESH':
        o.hide_render = o.name not in COL
        if o.name in COL:
            o.data = o.data.copy()
            mat = bpy.data.materials.new(o.name); mat.diffuse_color = COL[o.name]
            if o.data.materials:                    # slot 1, if there is one: the engraved grooves, black as if painted
                o.data.materials[0] = mat
            else:
                o.data.materials.append(mat)
            for p in o.data.polygons:
                p.use_smooth = False


def shoot(name, direction, target, scale, res=(1400, 1100)):
    sc.render.resolution_x, sc.render.resolution_y = res
    cd.type = 'ORTHO'; cd.ortho_scale = scale
    d = Vector(direction).normalized(); cam.location = Vector(target) - d * 3000
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('PICTURE', name)


MID = (0, 100, 340)
shoot('speaker_front', (-0.75, 1.0, -0.28), (0, 60, 320), 1080)
shoot('speaker_rear', (-0.8, -1.0, -0.30), (0, 60, 320), 1080)
shoot('speaker_side', (-1, 0, 0), MID, 900)
shoot('ornament_stripe', (-0.62, -1.0, -0.55), (0, 120, 400), 620, (1200, 1200))
D = bpy.data.objects
for n in ABOVE_BASE:
    D[n].hide_render = True
shoot('ornament_base', (0, 0.75, -1.0), (0, -110, 80), 300, (1400, 800))
for n in ABOVE_BASE:
    D[n].hide_render = False
for n, m in MOVES.items():
    D[n].location = Vector(m)
shoot('speaker_exploded', (-1.0, 0.62, -0.28), (0, 130, 440), 1250, (1600, 1250))
for n in MOVES:
    D[n].location = (0, 0, 0)
x = 0.0
for n in LAYOUT:
    o = D[n]; R = TURN[n].to_4x4(); pts = [R @ v.co for v in o.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    o.matrix_world = Matrix.Translation((x - lo[0], -(lo[1] + hi[1]) / 2, -lo[2])) @ R; x += hi[0] - lo[0] + 70
bed = bpy.data.meshes.new('bed'); bed.from_pydata([(-60, -300, 0), (x + 10, -300, 0), (x + 10, 300, 0), (-60, 300, 0)], [], [(0, 1, 2, 3)])
b = bpy.data.objects.new('bed', bed); sc.collection.objects.link(b)
bed.materials.append(bpy.data.materials.new('bed')); bed.materials[0].diffuse_color = (0.93, 0.94, 0.95, 1)
shoot('parts_print_position', (0.0, 1.0, -0.38), (x / 2 - 30, 0, 215), x * 1.08, (2000, 900))
