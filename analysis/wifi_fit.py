"""wifi_fit.py - does the optical input module of the Wi-Fi option fit the amplifier bay? READ-ONLY: never saves the .blend.

Run from the project folder:
  blender -b tl_v2.blend --python analysis/wifi_fit.py

TinySine's TOSLINKBee takes the Bluetooth module's place on the board (docs/wifi-lossless.md), the TSA7802B
(board_tsa7802.py). Its socket looks out to the left, where the bay has its middle guard bar. This script puts the
module, its socket and the plug into the bay as boxes and tests them against the body's surface, with that bar in place
and cut out, and draws docs/images/wifi_module_fit.png.
Module: 40 x 35 x 20 mm (TinySine). It stands in the Bluetooth module's two header rows, centred on them as it was on
the TSA7804's header J1; every box below is placed from that centre.
How high it sits above the board is not published, so three heights are tried.
Prior art checked: the checks in build_tl_v2.py (BOARD_PARTS, BOARD_ACCESS) cover the board as sold; this adds the option.
"""
import bpy, bmesh, json, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import board_tsa7802 as amp                         # noqa: E402
U0, BY = amp.U0, amp.Y                              # BOARD_U0, BOARD_Y of build_tl_v2.py
ZT = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))['params']['BOARD_Z'] + amp.T   # the board's top face
HDR = (-45.1, -25.1)                                # u of the Bluetooth module's two header rows (datasheet p. 10)
A = (HDR[0] + HDR[1]) / 2 - 17.0                    # u of the optical module's left edge, the side its socket faces
CUT = (-72.6, -67.4, 224.0, 251.5, 15.0, 46.9)     # the middle guard bar, from the floor to the side rail
HIGH, LOW, TURN = 10.0, 6.0, 110                   # mm: raised HIGH at the edge of the bay, LOW from TURN mm before its place
SIDES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
sc = bpy.context.scene


def corners(b):
    return [Vector((x, y, z)) for x in b[0:2] for y in b[2:4] for z in b[4:6]]


def add_box(name, b, colour=None):
    me = bpy.data.meshes.new(name); me.from_pydata(corners(b), [], SIDES)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    if colour:
        ob.color = colour
    return ob


def tree(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    t = BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    e.to_mesh_clear()
    return t


def on_board(u0, u1, v0, v1, w0, w1, lift=0.0):
    """a box in the board's frame (see BOARD_PARTS) -> the speaker's"""
    return (u0 - U0, u1 - U0, BY + v0, BY + v1, ZT + lift + w0, ZT + lift + w1)


body = bpy.data.objects['TL2_Body']
whole = tree(body)
knife = add_box('wifi_cut', CUT)
m = body.modifiers.new('wifi_cut', 'BOOLEAN'); m.operation, m.object, m.solver = 'DIFFERENCE', knife, 'EXACT'
cut = tree(body)
free = lambda t, b: not t.overlap(BVHTree.FromPolygons(corners(b), SIDES))
ok = True
for w in (5.5, 7.0, 9.0):
    s = w + 1.6                                     # the socket stands on the module's own board
    xe = A - 41 - U0                                # the plug's far end, where the cable leaves it
    tests = [('module', on_board(A, A + 34, -17.5, 17.5, w, w + 4)), ('socket', on_board(A - 6, A + 4, -5, 5, s, s + 10)),
             ('plug, axis 4.5 up', on_board(A - 41, A - 6, -6, 6, s - 1.5, s + 10.5)), ('plug, axis 6.5 up', on_board(A - 41, A - 6, -6, 6, s + 0.5, s + 12.5)),
             ('module, the way in, raised %g' % HIGH, on_board(A + 4 + TURN, A + 280, -17.5, 17.5, w, s + 10, HIGH)),
             ('module, the rest, raised %g' % LOW, on_board(A + 4, A + 190, -17.5, 17.5, w, s + 10, LOW)),
             ('socket, the way in, raised %g' % HIGH, on_board(A - 6 + TURN, A + 280, -5, 5, s, s + 10, HIGH)),
             ('socket, the rest, raised %g' % LOW, on_board(A - 6, A + 190, -5, 5, s, s + 10, LOW)),
             ('cable', (xe - 66, xe, BY - 8, BY + 8, ZT + 6.3, ZT + 26.3))]
    for name, b in tests:
        a, c = free(whole, b), free(cut, b); ok &= c
        print('module %.1f mm above the board: %-42s bar in place: %-7s bar cut out: %s' % (w, name, 'clear' if a else 'TOUCHES', 'clear' if c else 'TOUCHES'))
proxy = bpy.data.objects['TL2_BoardProxy']          # the board itself, pushed in from the right the same way
board_ok = True
for dx, lift in [(x, LOW) for x in range(0, TURN + 1)] + [(x, HIGH) for x in range(TURN, 171)]:
    t = BVHTree.FromPolygons([proxy.matrix_world @ v.co + Vector((dx, 0, lift)) for v in proxy.data.vertices], [tuple(q.vertices) for q in proxy.data.polygons])
    board_ok &= not whole.overlap(t)
ok &= board_ok
print('the whole board sliding in, raised %g mm and then %g mm, every millimetre of the way: %s' % (HIGH, LOW, 'clear' if board_ok else 'TOUCHES'))
combo = (-43.5, 43.5, 241.0, 271.0, 71.2, 89.2)     # the 3-in-1 module, 87 x 30 mm and 18 high, lying on the guard bars, sockets to the rear
room = (-25.0, 25.0, 271.0, 311.0, 72.0, 88.0)
cap = tree(bpy.data.objects['TL2_RearCap'])
c3 = all(free(t, b) for t in (whole, cap) for b in (combo, room)); ok &= c3
print('3-in-1 module on top of the guard bars, with room for its plugs: %s' % ('clear' if c3 else 'TOUCHES'))
print('RESULT: the option fits once the middle guard bar is cut out' if ok else 'RESULT: does not fit')

# the picture
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = o.name not in ('TL2_Body', 'TL2_BoardProxy')
body.color, bpy.data.objects['TL2_BoardProxy'].color = (0.62, 0.66, 0.70, 1), (0.20, 0.42, 0.26, 1)
bar = bpy.data.objects.new('wifi_bar', body.data.copy()); sc.collection.objects.link(bar); bar.color = (0.85, 0.10, 0.08, 1)
m2 = bar.modifiers.new('bar', 'BOOLEAN'); m2.operation, m2.object, m2.solver = 'INTERSECT', knife, 'EXACT'
w = 7.0
add_box('wifi_module', on_board(A, A + 34, -13.5, 13.5, w, w + 1.6), (0.10, 0.25, 0.75, 1))
add_box('wifi_socket', on_board(A - 6, A + 8, -5, 5, w + 1.6, w + 11.6), (0.10, 0.25, 0.75, 1))
add_box('wifi_plug', on_board(A - 26, A - 6, -4.5, 4.5, w + 2.6, w + 11.6), (0.95, 0.60, 0.10, 1))
add_box('wifi_cable', on_board(A - 70, A - 26, -1.5, 1.5, w + 5.6, w + 8.6), (0.95, 0.60, 0.10, 1))
for o in list(sc.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o)
cam_d = bpy.data.cameras.new('wifi'); cam = bpy.data.objects.new('wifi', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.type, cam_d.ortho_scale, cam_d.clip_end = 'ORTHO', 215.0, 10000.0
d = Vector((-1.0, 0.62, 0.42)).normalized()
cam.location = Vector((A - U0 + 5.5, BY, 42.0)) + d * 4000.0; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = 'STUDIO', 'OBJECT', True, False
sc.world = sc.world or bpy.data.worlds.new('wifi'); sc.world.color = (1.0, 1.0, 1.0)
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1100, 760, 100
sc.render.filepath = os.path.join(HERE, 'docs', 'images', 'wifi_module_fit.png')
bpy.ops.render.render(write_still=True)
