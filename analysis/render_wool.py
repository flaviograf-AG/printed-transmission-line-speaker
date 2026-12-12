"""Pictures of the wool holders (decision 37) and the two speaker-cable pipes under the rear cap. Run:
blender -b tl_v2.blend --python analysis/render_wool.py
Writes renders_tl_v2/26_* to 28_*, 37_*, 38_* and 39_*. Thin slices are cut from copies of the parts (EXACT boolean intersect); the parts in
the file are not changed or saved."""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'renders_tl_v2')
REP = json.load(open(os.path.join(HERE, 'tl_v2_report.json')))
P = REP['params']
Z3, Z4, ZMID, YJ = P['Z3'], P['Z4'], P['ZMID'], P['YJ']
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'
sc.display.shading.show_cavity = True
sc.world = bpy.data.worlds.new('w'); sc.world.color = (1, 1, 1)
sc.display.shading.background_type = 'WORLD'
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 1; cd.clip_end = 20000


def box(name, lo, hi, mat=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[i] if v.co[i] < 0 else hi[i] for i in range(3)])
    if mat is not None:
        bmesh.ops.transform(bm, matrix=mat, verts=bm.verts[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob


def cut(src, name, lo, hi, mat=None, colour=(0.55, 0.45, 0.3, 1.0)):
    ob = bpy.data.objects[src].copy(); ob.data = ob.data.copy(); ob.name = name; sc.collection.objects.link(ob)
    b = box(name + '_box', lo, hi, mat)
    m = ob.modifiers.new('b', 'BOOLEAN'); m.operation = 'INTERSECT'; m.object = b; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects:
        o.select_set(False)
    ob.select_set(True); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(b)
    ob.color = colour
    return ob


def only(names):
    for o in sc.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in names


def shoot(name, loc, target, scale=None, lens=None, res=(1400, 1000)):
    sc.render.resolution_x, sc.render.resolution_y = res
    if scale is not None:
        cd.type = 'ORTHO'; cd.ortho_scale = scale
    else:
        cd.type = 'PERSP'; cd.lens = lens
    cam.location = Vector(loc); d = (Vector(target) - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)


gates = {g['leg']: g for g in REP['wool']['gates']}
y3 = gates['run3']['fins'][0]['y_range']
# run 3: looking forward into it from its rear opening (the cap off), then the top and bottom fins side-on
nm = '26_wool_run3_from_rear'
cut('TL2_Body', nm, (-120, y3[0] - 40, Z3 - 120), (120, YJ + 1, Z3 + 120)); only({nm})
shoot(nm, (0, YJ + 260, Z3 + 25), (0, (y3[0] + y3[1]) / 2, Z3), lens=50)
nm = '26_wool_run3_profile_x0'
cut('TL2_Body', nm, (-1.6, y3[0] - 30, Z3 - 100), (1.6, YJ + 1, Z3 + 100)); only({nm})
shoot(nm, (500, (y3[0] + y3[1]) / 2 + 10, Z3), (0, (y3[0] + y3[1]) / 2 + 10, Z3), scale=280)
# rear cap: looking into it from its joint face, then one fin of the head-side leg square-on
nm = '27_wool_cap_from_joint'
cut('TL2_RearCap', nm, (-200, 205.0, 150), (200, 400, 620), colour=(0.45, 0.5, 0.6, 1.0)); only({nm})
shoot(nm, (0, -400, ZMID), (0, 300, ZMID), lens=42, res=(1100, 1300))
f = gates['head_leg']['fins'][0]
w = Vector(f['eye_dir'])
beta = math.atan2(-w.z, w.x)                    # rotation about Y that takes +x to the fin's normal
mat = Matrix.Translation((0.0, 0.0, Z4)) @ Matrix.Rotation(beta, 4, 'Y')
nm = '27_wool_cap_fin_profile'
cut('TL2_RearCap', nm, (-1.7, 205.0, -120), (1.7, 300, 120), mat, colour=(0.45, 0.5, 0.6, 1.0)); only({nm})
e = Vector(f['eye_world'])
shoot(nm, e + 400 * w, e, scale=90)
# the dome's holders (2026-12-10): the cap cut along its middle, looking at the +x side wall from inside
nm = '37_wool_cap_dome_side'
cut('TL2_RearCap', nm, (0.0, 205.0, 150), (200, 400, 620), colour=(0.45, 0.5, 0.6, 1.0)); only({nm})
shoot(nm, (-500, 300, ZMID), (0, 300, ZMID), scale=430)
nm = '37_wool_cap_dome_from_joint'
cut('TL2_RearCap', nm, (-200, 240.0, 150), (200, 400, 620), colour=(0.45, 0.5, 0.6, 1.0)); only({nm})
shoot(nm, (0, -400, ZMID), (0, 300, ZMID), lens=42, res=(1100, 1300))
# the two plain thread eyes on the dome's outer wall: side-on in a slice along the middle, and looking in from the bulb's neck
nm = '39_crown_eyes_profile'
cut('TL2_RearCap', nm, (-2.2, 205.0, ZMID), (2.2, 400, 620), colour=(0.45, 0.5, 0.6, 1.0)); only({nm})
shoot(nm, (-500, 300, ZMID + 95), (0, 300, ZMID + 95), scale=240)
only({'TL2_RearCap'}); bpy.data.objects['TL2_RearCap'].hide_render = False
shoot('39_crown_eyes_from_the_neck', (30, 90, 560), (10, 340, 470), lens=26, res=(1400, 1000))
# the cage hooks with their eyes (2026-12-10): a thin slab through one hook and its bar, square-on, and the cage from the driver's side
hk = REP.get('cage_hooks')
if hk:
    th = math.radians(60.0)
    w = Vector((math.cos(th), 0.0, math.sin(th)))
    e = Vector((hk['hoop_r'] * math.sin(th), hk['eyes_at_y'], Z4 - hk['hoop_r'] * math.cos(th)))
    mat = Matrix.Translation((0.0, 0.0, Z4)) @ Matrix.Rotation(-th, 4, 'Y')
    nm = '37_cage_hook_eye_profile'
    cut('TL2_Head', nm, (-1.6, hk['eyes_at_y'] - 20, -130), (1.6, hk['eyes_at_y'] + 30, 0), mat); only({nm})
    shoot(nm, e + 400 * w, e, scale=70)
    nm = '37_cage_hooks_from_driver'
    cut('TL2_Head', nm, (-130, hk['eyes_at_y'] - 30, Z4 - 130), (130, hk['cage_tip_y'] + 18, Z4 + 130)); only({nm})
    shoot(nm, (150, hk['eyes_at_y'] - 330, Z4 + 120), (0, hk['eyes_at_y'], Z4), lens=60)
# the bulb from the side, cut along its middle: cage, its hooks, and the ring of holders in the neck (version 3)
nm = '38_cage_and_neck_cut'
cut('TL2_Head', nm, (-1.5, -190.0, Z4 - 215), (215, 206, Z4 + 215)); only({nm})
shoot(nm, (-900, 20, Z4), (0, 20, Z4), scale=440)
f = gates['neck']['fins'][1]; e, w = Vector(f['eye_world']), Vector(f['eye_dir'])
mat = Matrix.Translation((0.0, 0.0, Z4)) @ Matrix.Rotation(math.atan2(-w.z, w.x), 4, 'Y')
nm = '38_neck_fin_profile'
cut('TL2_Head', nm, (-1.7, 90.0, -130), (1.7, 206, 130), mat); only({nm})
shoot(nm, e + 400 * w, e, scale=90)
# the two cable pipes under the rear cap's lower leg: from below and behind, a level cut through both bores seen from
# below, and an upright cut along one bore seen from the side
c = REP['cable']
xm = sum(x for x, _ in c['centres_xy']) / 2; yc = c['centres_xy'][0][1]; zf = c['foot_z']; zt = zf + c['length_mm'][1]
tan = (0.45, 0.5, 0.6, 1.0)
nm = '28_cable_pipes_from_below'
cut('TL2_RearCap', nm, (xm - 110, 204.0, zf - 20), (xm + 110, 300, zf + 110), colour=tan); only({nm})
shoot(nm, (xm + 90, yc + 230, zf - 150), (xm, yc + 4, zf + 14), lens=70)
nm = '28_cable_pipes_cut_level'
cut('TL2_RearCap', nm, (xm - 45, 204.0, zf + 6.0), (xm + 45, 250, zf + 7.5), colour=tan); only({nm})
shoot(nm, (xm, yc, zf - 400), (xm, yc, zf), scale=70)
nm = '28_cable_pipes_cut_along'
x0 = c['centres_xy'][0][0]
cut('TL2_RearCap', nm, (x0 - 0.6, 204.0, zf - 10), (x0 + 0.6, 250, zt + 25), colour=tan); only({nm})
shoot(nm, (x0 + 400, yc + 8, (zf + zt) / 2 + 5), (x0, yc + 8, (zf + zt) / 2 + 5), scale=80)
print('WOOL RENDERS done')
