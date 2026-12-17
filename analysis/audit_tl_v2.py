"""audit_tl_v2.py - measure and render the built enclosure. READ-ONLY: never saves the .blend.

Run from the project folder:
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/audit_tl_v2.py

Reads tl_v2_report.json (written by build_tl_v2.py), adds an "audit" block to it, and writes
pictures into renders_tl_v2/.
Checks: closed meshes, bed fit per print orientation, air-path area at every station against the
target, ray audit (air gap and wall thickness), clearance between the parts, and nothing in front of
the documented waveguide surface, head and ring together (rays every 1 mm and 1 deg).
"""
import bpy, bmesh, sys, os, json, math
from math import pi, sin, cos, sqrt, radians
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import es_profile as es             # the waveguide's curve: the one definition the build also reads
REP = os.path.join(HERE, 'tl_v2_report.json')
OUT = os.path.join(HERE, 'renders_tl_v2')
os.makedirs(OUT, exist_ok=True)
rep = json.load(open(REP))
BED = (420.0, 420.0, 500.0)
MAXFOOT, MAXH = 418.0, 495.0
PARTS = {'head': 'TL2_Head', 'body': 'TL2_Body', 'cap': 'TL2_RearCap'}
ON_HEAD = ('TL2_Ring',)          # pictures only: shown, hidden and cut together with the head
LONG_T = 2.5


def bm_of(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.transform(ob.matrix_world)
    return bm


def loops_from_cut(geom_cut):
    """closed outlines of a plane cut; a chain whose two ends lie within 1 mm (a sliver face the cut skipped) counts as closed"""
    edges = [e for e in geom_cut if isinstance(e, bmesh.types.BMEdge)]
    adj = {}
    for e in edges:
        a, b = e.verts
        adj.setdefault(a.index, []).append(b.index); adj.setdefault(b.index, []).append(a.index)
    co = {v.index: v.co.copy() for e in edges for v in e.verts}
    seen = set(); loops = []
    starts = [k for k, v in adj.items() if len(v) == 1] + list(adj.keys())      # chain ends first
    for start in starts:
        if start in seen:
            continue
        loop = [start]; seen.add(start); cur = start; prev = None; closed = False
        while True:
            nxt = None
            for n in adj[cur]:
                if n == prev:
                    continue
                if n == start and len(loop) > 2:
                    closed = True; break
                if n not in seen:
                    nxt = n; break
            if closed or nxt is None:
                break
            loop.append(nxt); seen.add(nxt); prev, cur = cur, nxt
        if not closed and len(loop) > 5 and (co[loop[0]] - co[loop[-1]]).length < 1.0:
            closed = True
        if closed:
            loops.append([co[i] for i in loop])
    return loops


def area2d(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))


def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def air_area(ob, C, T, U, V, half_w, half_h, n=2.0):
    """net air area of the duct around C in the plane (C, normal T): holes minus islands inside them. Only loops whose
    middle lies inside the duct's own outline (a superellipse of exponent n, 3 mm grown) count: since 2026-12-10 the
    body's nut slots are closed voids in the collar, and the station inside the collar counted two of them as air."""
    bm = bm_of(ob)
    bm.verts.index_update()
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=C, plane_no=T)
    bm.verts.index_update()
    loops3 = loops_from_cut(r['geom_cut'])
    bm.free()
    polys = [[((p - C).dot(U), (p - C).dot(V)) for p in L] for L in loops3]
    tot = 0.0; n_used = 0
    for i, P in enumerate(polys):
        cx = sum(q[0] for q in P) / len(P); cy = sum(q[1] for q in P) / len(P)
        if (abs(cx) / (half_w + 3.0)) ** n + (abs(cy) / (half_h + 3.0)) ** n > 1.0:
            continue
        k3 = len(P) // 3                              # a boundary point whose height is unlikely to match another loop's vertex
        probe_pt = (0.5 * (P[k3][0] + P[k3 + 1][0]) + 1.7e-4, 0.5 * (P[k3][1] + P[k3 + 1][1]) + 1.2345e-4)
        depth = sum(1 for j, Q in enumerate(polys) if j != i and inside(probe_pt, Q))
        a = abs(area2d(P))
        if depth % 2 == 1:
            tot += a; n_used += 1
        elif depth >= 2:
            tot -= a
    return tot, n_used


def ray_gap(bvh, C, D, maxd=600.0):
    """along +D and -D from C: distance to the first surface each way, and the wall thickness behind it"""
    out = []
    for sgn in (1.0, -1.0):
        d = D * sgn
        h1 = bvh.ray_cast(C, d, maxd)
        if h1[0] is None:
            out.append((None, None)); continue
        h2 = bvh.ray_cast(h1[0] + d * 0.01, d, maxd)
        out.append((h1[3], (h2[3] + 0.01) if h2[0] is not None else None))
    return out


audit = {'parts': {}, 'stations': [], 'clearance': {}, 'problems': []}
obs = {k: bpy.data.objects[v] for k, v in PARTS.items()}
bvh = {}
for k, ob in obs.items():
    bm = bm_of(ob)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    ext = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    # print orientation: Y vertical for all three parts (footprint X x Z)
    fits = ext[0] <= MAXFOOT and ext[2] <= MAXFOOT and ext[1] <= MAXH
    audit['parts'][k] = dict(object=ob.name, nonmanifold=nm, plastic_cm3=round(bm.calc_volume(signed=True) / 1000, 1),
                             extent_x=round(ext[0], 1), extent_y=round(ext[1], 1), extent_z=round(ext[2], 1),
                             print='Y vertical: footprint X x Z, height Y', fits_bed=fits,
                             bbox=[round(v, 1) for v in (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))])
    if nm:
        audit['problems'].append('%s: %d non-manifold edges' % (k, nm))
    if not fits:
        audit['problems'].append('%s does not fit the bed: %s' % (k, [round(e, 1) for e in ext]))
    bvh[k] = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()

def hole_section(st):
    """air the station's plane finds in the lightening holes of the body's ribs: chord of the plane through each hole
    (in the rib's own Y-Z plane, within the section's height) times the rib's thickness"""
    if st['part'] != 'body' or not st['ribs']:
        return 0.0
    C = Vector(st['c']) + Vector(st['tan']).normalized() * 0.37
    T = Vector(st['tan']).normalized(); V = Vector(st['hd']).normalized()
    lim = st['half_h'] + 3.0
    tot = 0.0
    for r in rep.get('rib_holes', {}).get('ribs', []):
        if r['part'] != 'body':
            continue
        for h in r['holes']:
            P = [Vector((0.0, q[0], q[1])) for q in h]
            d = [(q - C).dot(T) for q in P]
            ts = []
            for i in range(4):
                j = (i + 1) % 4
                if (d[i] > 0) != (d[j] > 0):
                    q = P[i] + (P[j] - P[i]) * (d[i] / (d[i] - d[j]))
                    ts.append((q - C).dot(V))
            if len(ts) == 2:
                lo, hi = max(min(ts), -lim), min(max(ts), lim)
                tot += max(0.0, hi - lo) * r['t']
    return tot


# ---- stations: area and ray audit
X = Vector((1.0, 0.0, 0.0))
worst = 0.0
for st in rep['stations']:
    ob = obs[st['part']]
    C = Vector(st['c']); T = Vector(st['tan']).normalized(); V = Vector(st['hd']).normalized()
    meas, n_loops = air_area(ob, C + T * 0.37, T, X, V, st['half_w'], st['half_h'], st.get('n', 2.0))   # just off the mesh's own ring planes
    tgt = st['area']
    rib_area = st['ribs'] * LONG_T * 2 * st['half_h'] * 0.98
    tgt_net = tgt - rib_area + hole_section(st)   # where the plane passes through lightening holes, they are air
    in_cage = st['part'] == 'head' and -40.0 < st['c'][1] < 178.0
    dev = 100.0 * (meas - tgt_net) / tgt_net if tgt_net > 0 else 0.0
    # ray audit: probe point off the centre rib, direction along the section height
    # off the ribs, off the wool holders standing at x = 0 in the cap and run 3 (2026-12-08), and off mesh edges
    probe = C + X * (8.75 if st['ribs'] or st['part'] == 'cap' or st.get('seg') == 'run3' else 0.37) + T * 0.41
    D = V
    if st['part'] == 'head':                      # aim between the cage bars (168 degrees from the body side)
        D = Vector((sin(radians(168)), 0.0, -cos(radians(168))))
    g = ray_gap(bvh[st['part']], probe, D)
    gap = (g[0][0] + g[1][0]) if g[0][0] is not None and g[1][0] is not None else None
    walls = [w for (_, w) in g]
    n = st.get('n', 2.0)
    exp_gap = 2 * st['half_h'] * (1 - (abs(probe.x) / st['half_w']) ** n) ** (1 / n) if st['part'] != 'head' else None
    rec = dict(part=st['part'], seg=st.get('seg', ''), s=round(st['s'], 1), y=round(st['c'][1], 1), z=round(st['c'][2], 1),
               target_cm2=round(tgt / 100, 1), target_net_cm2=round(tgt_net / 100, 1), measured_cm2=round(meas / 100, 1),
               dev_pct=round(dev, 2), loops=n_loops, cage_zone=in_cage,
               gap=None if gap is None else round(gap, 1), gap_expected=None if exp_gap is None else round(exp_gap, 1),
               walls=[None if w is None else round(w, 1) for w in walls])
    audit['stations'].append(rec)
    if meas <= 0:
        audit['problems'].append('BLOCKED air path at s=%.0f (%s)' % (st['s'], st['part']))
    elif not in_cage and abs(dev) > 3.0:
        audit['problems'].append('area off by %.1f%% at s=%.0f (%s %s)' % (dev, st['s'], st['part'], st.get('seg', '')))
    if not in_cage:
        worst = max(worst, abs(dev))
    if exp_gap is not None and gap is not None and abs(gap - exp_gap) > max(3.0, 0.05 * exp_gap):
        audit['problems'].append('ray gap %.1f vs %.1f expected at s=%.0f' % (gap, exp_gap, st['s']))
    # under a gel-pad pocket the wall is 1 mm thinner by design (6 mm wall, 1 mm pocket)
    under_pad = any(abs(st['c'][1] - p['y']) < 17.0 and abs(probe.x - p['x']) < 13.5 for p in rep.get('pads', []))
    for w in walls:
        # near the joint face a cap station's ray towards the U's pivot crosses the web between the two openings and
        # comes out at the joint face, or since 2026-12-08 in the gasket groove cut into it (up to 1.5 mm deep): that
        # reading is the web, not the pipe's wall. The web beside the grooves is checked by check_grooves (land >= 1 mm).
        near_flange = st['part'] == 'cap' and (st is rep['stations'][0] or abs(st['c'][1] - rep['params']['YJC']) < 50.0)
        if w is not None and w < (4.9 if under_pad else 5.0) and st['part'] != 'head' and not near_flange:
            audit['problems'].append('thin wall %.1f mm at s=%.0f (%s)' % (w, st['s'], st.get('seg', '')))
audit['worst_area_dev_pct_outside_cage'] = round(worst, 2)

# ---- clearance between parts
def min_dist(a, b, step=1):
    bmA = bm_of(obs[a]); best = 1e9; where = None
    for i, v in enumerate(bmA.verts):
        if i % step:
            continue
        r = bvh[b].find_nearest(v.co, 30.0)
        if r[0] is not None and r[3] < best:
            best = r[3]; where = [round(c, 1) for c in v.co]
    bmA.free()
    return best, where

for a, b in (('head', 'body'), ('head', 'cap'), ('body', 'cap')):
    ov = len(bvh[a].overlap(bvh[b]))
    d, w = min_dist(a, b)
    audit['clearance']['%s-%s' % (a, b)] = dict(intersecting_face_pairs=ov, min_distance=round(d, 2), at=w)
    if ov:
        audit['problems'].append('%s and %s intersect (%d face pairs)' % (a, b, ov))

# ---- waveguide: nothing may stand in front of the documented acoustic surface.
# Rays from in front of the mouth, every 1 mm in radius and every 1 deg round the axis, out to 1 mm inside the outline: the first hit,
# on the head or on the ring round the driver, must be the surface itself (a fin outline once cut 2.2 mm in front of it at
# 12 azimuths; 32 probe points missed it). The two alignment marks are grooves on purpose: rays into them are counted apart.
WG_Z4 = rep['params']['Z4']
# petal rim (2026-12-13), written here a second time and not taken from the build script: outline between two radii, highest on the
# diagonals; from WG_BW inside it the surface bends back on a circle of radius WG_BR
WG_LO, WG_HI, WG_BW, WG_BR = (rep['params'][k] for k in ('RIM_LO', 'RIM_HI', 'RIM_BEND_W', 'RIM_BEND_R'))
WG_OUT = [WG_LO + (WG_HI - WG_LO) * (1 - math.cos(4 * 2 * pi * k / 2880)) / 2 for k in range(2880)]        # radius every 1/8 degree
WG_PTS = [(r * sin(2 * pi * k / 2880), r * cos(2 * pi * k / 2880)) for k, r in enumerate(WG_OUT)]


def wg_to_edge(x, z, k):
    """distance from (x, z) to the outline: the nearest of its points within 60 degrees of index k (0.5 mm apart)"""
    return math.sqrt(min((WG_PTS[(k + i) % 2880][0] - x) ** 2 + (WG_PTS[(k + i) % 2880][1] - z) ** 2 for i in range(-480, 481, 2)))


def in_mark(r, th):
    """does (r, th) fall in one of the alignment marks the build reports (0.1 mm margin)?"""
    for m in WG_MARKS:
        off = abs((math.degrees(th) - m['az'] + 180.0) % 360.0 - 180.0) * pi / 180.0 * r
        if m['r'][0] - 0.1 <= r <= m['r'][1] + 0.1 and off <= m['w'] / 2 + 0.1:
            return True
    return False


bm = bm_of(bpy.data.objects['TL2_Ring']); WG_RING = BVHTree.FromBMesh(bm); bm.free()
WG_MARKS = rep['ring']['marks']
wg_rays = wg_proud = wg_sunk = wg_marked = 0; wg_worst = (0.0, None, None); wg_deep = (0.0, None, None)
WG_START = es.R_S + 0.5            # the ring carries the curve from the driver frame's top edge, r = es.R_S (2026-12-17)
WG_Y0 = float(es.surface_y(es.R_LAND)) - 50.0
for ir in range(int(WG_HI - WG_START) + 1):
    r = WG_START + ir
    for k in range(360):
        th = 2 * pi * k / 360
        if r > WG_OUT[8 * k] - 1.0:
            continue
        if in_mark(r, th):
            wg_marked += 1
            continue
        o = Vector((r * sin(th), WG_Y0, WG_Z4 - r * cos(th)))
        hits = [h for h in (t.ray_cast(o, Vector((0.0, 1.0, 0.0))) for t in (bvh['head'], WG_RING)) if h[0] is not None]
        if not hits:
            continue
        h = min(hits, key=lambda h: h[3])
        wg_rays += 1
        e = WG_BW - wg_to_edge(r * sin(th), r * cos(th), 8 * k) if r > WG_LO - WG_BW - 1.0 else 0.0
        back = WG_BR - math.sqrt(WG_BR ** 2 - e * e) if e > 0 else 0.0
        d = (float(es.surface_y(r)) + back) - h[0].y    # > 0: something in front of the surface
        if d > 0.05:
            wg_proud += 1
            if d > wg_worst[0]:
                wg_worst = (round(d, 2), r, round(math.degrees(th), 1))
        d *= abs(h[1].y)                          # square to the surface: the bent edge is up to 64 degrees steep
        if -d > 0.3:                              # behind the curve by more than the facets explain (about 0.1 mm)
            wg_sunk += 1
        if -d > wg_deep[0]:
            wg_deep = (round(-d, 3), r, round(math.degrees(th), 1))
audit['waveguide'] = dict(rays=wg_rays, start_r=WG_START, in_marks=wg_marked, proud_over_0_05mm=wg_proud, worst_mm=wg_worst[0], worst_r=wg_worst[1],
                         worst_azimuth_deg=wg_worst[2], behind_over_0_3mm=wg_sunk, deepest_behind_mm=wg_deep[0], deepest_r=wg_deep[1])
if wg_sunk:
    audit['problems'].append('waveguide: %d rays find the surface more than 0.3 mm behind the curve (deepest %.2f mm at r=%.1f)'
                             % (wg_sunk, wg_deep[0], wg_deep[1]))
if wg_proud:
    audit['problems'].append('waveguide: %d of %d rays hit something in front of the acoustic surface (worst %.2f mm at r=%.1f, %.1f deg)'
                             % (wg_proud, wg_rays, wg_worst[0], wg_worst[1], wg_worst[2]))

# ---- air volume and line length
st = rep['stations']
vol = sum(0.5 * (st[i]['area'] + st[i + 1]['area']) * (st[i + 1]['s'] - st[i]['s']) for i in range(len(st) - 1))
audit['air_volume_l_between_stations'] = round(vol / 1e6, 1)
audit['line_length_mm'] = round(rep['line_length'], 1)

# ---- renders (workbench, orthographic)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_xray = False
cols = {'head': (0.80, 0.80, 0.84, 1), 'body': (0.62, 0.70, 0.80, 1), 'cap': (0.85, 0.72, 0.55, 1), 'TL2_Ring': (0.62, 0.64, 0.72, 1)}
riders = [bpy.data.objects[n] for n in ON_HEAD]
pics = dict(obs, **{o.name: o for o in riders})   # everything the pictures show
for k, ob in pics.items():
    ob.color = cols[k]


def show_head(on):
    for o in [obs['head']] + riders:
        o.hide_render = not on


cam_d = bpy.data.cameras.new('audit_cam'); cam = bpy.data.objects.new('audit_cam', cam_d); sc.collection.objects.link(cam)
cam_d.type = 'ORTHO'; cam_d.clip_start = 1.0; cam_d.clip_end = 20000.0
sc.camera = cam
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = False
ctr = Vector((0.0, 110.0, 345.0))


def shoot(name, direction, scale=900.0, res=(900, 900), target=ctr):
    d = Vector(direction).normalized()
    cam.location = target + d * 4000.0
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_d.ortho_scale = scale
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)


shoot('01_side_left', (-1, 0, 0))
shoot('02_front', (0, -1, 0))
shoot('03_rear', (0, 1, 0))
shoot('04_three_quarter', (-1, -1.2, 0.6), scale=1000.0)
shoot('05_three_quarter_rear', (1, 1.2, 0.5), scale=1000.0)
shoot('06_top', (0, 0, 1))
# section: keep the -X half of copies, look from +X
halves = []
for k, ob in pics.items():
    bm = bm_of(ob)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.6, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    me = bpy.data.meshes.new('sec_' + k); bm.to_mesh(me); bm.free()
    h = bpy.data.objects.new('sec_' + k, me); sc.collection.objects.link(h); h.color = cols[k]
    halves.append(h); ob.hide_render = True
shoot('07_section_centre', (1, 0, 0), res=(1100, 1100))
shoot('08_section_three_quarter', (1, -0.9, 0.45), scale=1000.0, res=(1100, 1100))
shoot('09_section_head_zoom', (1, -0.25, 0.1), scale=520.0, res=(1100, 1100), target=Vector((0.0, 10.0, rep['params']['Z4'])))
shoot('10_section_mouth_zoom', (1, -0.6, 0.3), scale=420.0, res=(1100, 900), target=Vector((0.0, -60.0, 90.0)))
for h in halves:
    bpy.data.objects.remove(h)
halves = []
for k, ob in pics.items():                        # second section, between the ribs (x = 26)
    bm = bm_of(ob)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(26.0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    me = bpy.data.meshes.new('sec2_' + k); bm.to_mesh(me); bm.free()
    h = bpy.data.objects.new('sec2_' + k, me); sc.collection.objects.link(h); h.color = cols[k]
    halves.append(h)
shoot('12_section_x26', (1, 0, 0), res=(1100, 1100))
for h in halves:
    bpy.data.objects.remove(h)
for ob in pics.values():
    ob.hide_render = False
# single parts in their print orientation is the same as the model's Y axis; show each alone (the head with its ring)
for k, ob in obs.items():
    for o in pics.values():
        o.hide_render = o is not ob and not (k == 'head' and o in riders)
    shoot('11_part_%s' % k, (-1, -1.1, 0.7), scale=760.0)
    if k == 'body':
        shoot('13_body_from_above_front', (-0.5, -1.0, 1.4), scale=620.0, target=Vector((0.0, 0.0, 150.0)))
        shoot('14_body_from_below_rear', (0.6, 1.0, -0.8), scale=620.0, target=Vector((0.0, 0.0, 150.0)))
for o in pics.values():
    o.hide_render = o not in riders
shoot('11_part_ring', (-0.35, -1.0, 0.55), scale=230.0, target=Vector((0.0, -125.0, rep['params']['Z4'])))     # the ring alone, in place
for o in pics.values():
    o.hide_render = False
# base, board bay and handles (2026-12-07); the board is shown as boxes from its STEP model, not printed
proxy = bpy.data.objects.get('TL2_BoardProxy')
shoot('15_base_from_below', (0.25, 0.3, -1), scale=560.0, target=Vector((0.0, 50.0, 0.0)))
if proxy is not None:
    proxy.hide_render = False
obs['cap'].hide_render = True
shoot('16_board_bay_rear', (0.9, 1.3, 0.75), scale=330.0, target=Vector((0.0, 230.0, 40.0)))
# guard bars (2026-12-10): the closed left side, straight from behind, and from above with the head hidden too
shoot('29_bay_bars_left_rear', (-0.9, 1.3, 0.75), scale=330.0, target=Vector((0.0, 230.0, 40.0)))
shoot('29_bay_bars_from_behind', (0, 1, 0.12), scale=300.0, target=Vector((0.0, 230.0, 45.0)))
show_head(False)
shoot('29_bay_bars_from_above', (0, 0.35, 1), scale=300.0, target=Vector((0.0, 240.0, 40.0)))
show_head(True)
shoot('17_base_side', (-1, 0, 0.05), scale=380.0, target=Vector((0.0, 140.0, 60.0)))
obs['cap'].hide_render = False
if proxy is not None:
    proxy.hide_render = True
shoot('18_handle_from_behind', (0.25, 1, 0.15), scale=300.0, target=Vector((140.0, 230.0, rep['params']['ZMID'])))
shoot('19_handle_three_quarter', (0.9, 1.0, 0.35), scale=320.0, target=Vector((140.0, 230.0, rep['params']['ZMID'])))
shoot('20_handle_front_left', (-1, -0.7, 0.25), scale=340.0, target=Vector((-140.0, 210.0, rep['params']['ZMID'])))
show_head(False)                                # the fills in both bends' slits (2026-12-08)
shoot('21_bend_fills_side', (-1, 0.05, -0.12), scale=560.0, target=Vector((0.0, 40.0, 140.0)))
shoot('22_bend_fills_low_front', (-0.8, -0.6, -0.25), scale=420.0, target=Vector((0.0, 30.0, 130.0)))
show_head(True)
shoot('23_driver_ring_from_front', (-0.3, -1, 0.15), scale=240.0, target=Vector((0.0, -105.0, rep['params']['Z4'])))
# print redesign (2026-12-10): the cone behind the flare, and the 45-degree rings under the rear collars with their nut slots
shoot('33_head_cone_from_rear_side', (1, 0.9, 0.35), scale=640.0, target=Vector((0.0, -40.0, rep['params']['Z4'])))
obs['cap'].hide_render = True
shoot('34_nut_slots_side', (1, -0.55, 0.1), scale=340.0, target=Vector((60.0, 185.0, rep['params']['ZMID'])))
shoot('34_nut_slots_body_from_below', (0.5, -0.8, -0.9), scale=300.0, target=Vector((0.0, 185.0, rep['params']['Z3'] - 60.0)))
shoot('34_nut_slots_head_from_above', (0.5, -0.8, 0.9), scale=300.0, target=Vector((0.0, 185.0, rep['params']['Z4'] + 60.0)))
obs['cap'].hide_render = False
film = bpy.data.objects.get('TL2_PrintFilm')     # the loose plates printed inside the mouth, and the fins standing on the bed
if film is not None:
    film.hide_render = False; film.color = (0.9, 0.45, 0.1, 1.0)
    show_head(False)
    shoot('35_mouth_on_the_bed_with_print_film', (0.25, -1, 0.3), scale=260.0, target=Vector((0.0, -187.0, 34.0)))
    show_head(True)
    film.hide_render = True
guard = bpy.data.objects.get('TL2_Guard')        # driver protector and its magnet pockets (decision 45, 2026-12-10)
if guard is not None:
    z4 = rep['params']['Z4']
    guard.hide_render = False; guard.color = (0.95, 0.5, 0.1, 1.0)
    shoot('36_guard_front', (0, -1, 0), scale=470.0, target=Vector((0.0, -150.0, z4)))
    shoot('36_guard_three_quarter', (-0.8, -1, 0.45), scale=330.0, target=Vector((0.0, -140.0, z4)))
    obs['body'].hide_render = True; obs['cap'].hide_render = True; guard.hide_render = True
    shoot('36_magnet_pockets_from_behind', (0.35, 1, 0.9), scale=520.0, target=Vector((0.0, -60.0, z4)))
    show_head(False); guard.hide_render = False
    shoot('36_guard_alone_from_behind', (0.5, 1, 0.5), scale=300.0, target=Vector((0.0, -145.0, z4)))
    halves = []                                   # cut through the first seat: pocket, skin, foot
    sa = math.radians(rep['guard']['pockets'][0]['azimuth_deg']); sr, sn = Vector((sin(sa), 0, cos(sa))), Vector((cos(sa), 0, -sin(sa)))
    for ob in [obs['head'], guard] + riders:
        bm = bm_of(ob)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, z4)) + sn * 0.05, plane_no=sn, clear_outer=True)
        me = bpy.data.meshes.new('sec3'); bm.to_mesh(me); bm.free()
        h = bpy.data.objects.new('sec3_' + ob.name, me); sc.collection.objects.link(h); h.color = ob.color
        halves.append(h)
    guard.hide_render = True
    shoot('36_magnet_pocket_section', sn, scale=140.0, res=(1000, 1000), target=Vector((0.0, -122.0, z4)) + sr * 118.0)
    for h in halves:
        bpy.data.objects.remove(h)
    for ob in pics.values():
        ob.hide_render = False

# ---- acoustic re-check with the as-built areas (same rough 1-D model as analysis/tl_bulb.py; estimate only)
try:
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(HERE, 'analysis'))
    import numpy as np
    from tl_bulb import chain, sim, hp, vol
    from tl_model import rho, c
    L = rep['lengths']
    s_cap0 = L['head']; s_run3 = s_cap0 + L['gaskets'] + L['cap']; s_fb = s_run3 + L['run3']
    ss = [0.0] + [r['s'] for r in audit['stations']] + [rep['line_length']]
    AA = [240.5] + [r['measured_cm2'] for r in audit['stations']] + [audit['stations'][-1]['measured_cm2']]
    ff = np.logspace(np.log10(15), np.log10(1000), 500); HPF = hp(ff, 30); ww = 2 * np.pi * ff
    S_END = AA[-1] * 1e-4

    def estimate(fill_bulb, fill_cap, fill_run3, rac=20000.0, dense_len=74.0, nsub=4):
        els = []; pos = []
        for i in range(len(ss) - 1):
            for k in range(nsub):
                a0 = ss[i] + (ss[i + 1] - ss[i]) * k / nsub; a1 = ss[i] + (ss[i + 1] - ss[i]) * (k + 1) / nsub; sm = 0.5 * (a0 + a1)
                R = fill_bulb if sm < s_cap0 else (fill_cap if sm < s_run3 else (fill_run3 if sm < s_fb else 0.0))
                els.append(['duct', float(np.interp(sm, ss, AA)) * 1e-4, (a1 - a0) / 1000.0, R]); pos.append(sm)
        idx = [i for i, q in enumerate(pos) if q < dense_len]
        kk = rac / sum(els[i][2] / els[i][1] for i in idx)
        for i in idx:
            els[i][3] = kk
        els = [tuple(e) for e in els]
        r = sim(ff, els, S_END, filt=HPF); x = r['x'] * 15.5 / 2.83 * 1e3; spl = r['spl']
        A_, B_, C_, D_ = chain(ff, els); ka = ww / c * np.sqrt(S_END / np.pi)
        H = 1 / (C_ * (rho * c / S_END * ((ka ** 2) / 2 + 1j * 0.85 * ka)) + D_)
        m = (ff >= 30) & (ff <= 120); b2 = (ff > 60) & (ff < 250); band = (ff >= 150) & (ff <= 250)
        return dict(fill=[fill_bulb, fill_cap, fill_run3], cone_travel_mm=round(float(x[m].max()), 2),
                    level_40_50_60_100=[round(float(np.interp(q, ff, spl)), 1) for q in (40, 50, 60, 100)],
                    spread_60_250_db=round(float(spl[b2].max() - spl[b2].min()), 1),
                    deepest_port_loss_150_250_db=round(float((20 * np.log10(np.abs(1 - H[band]))).min()), 1), air_l=round(vol(els), 1))
    audit['estimate'] = dict(note='rough 1-D estimate, amplifier\'s whole 30 W, cone travel as peak, 30 Hz high-pass, dense zone 20000 Pa.s/m3; fill = flow resistivity in bulb rest / rear cap / run 3',
                             cases=[estimate(1000, 1000, 1000), estimate(1000, 1000, 0), estimate(500, 500, 500), estimate(4000, 1000, 2000)])
    for cse in audit['estimate']['cases']:
        print('ESTIMATE', json.dumps(cse))
except Exception as ex:
    audit['estimate'] = {'error': repr(ex)}
    print('ESTIMATE failed', repr(ex))

rep['audit'] = audit
json.dump(rep, open(REP, 'w'), indent=1)
print('AUDIT parts', json.dumps(audit['parts']))
print('AUDIT clearance', json.dumps(audit['clearance']))
print('AUDIT waveguide', json.dumps(audit['waveguide']))
print('AUDIT worst area deviation outside cage zone: %.2f %%' % worst)
print('AUDIT air volume %.1f L, line %.1f mm' % (audit['air_volume_l_between_stations'], audit['line_length_mm']))
print('AUDIT problems (%d):' % len(audit['problems']))
for p in audit['problems'][:40]:
    print('   -', p)
print('STATIONS s | seg | target net | measured | dev% | gap/exp | walls')
for r in audit['stations']:
    print('  %7.1f %-11s %7.1f %7.1f %6.2f  %s/%s  %s%s' % (r['s'], r['seg'], r['target_net_cm2'], r['measured_cm2'], r['dev_pct'],
                                                         r['gap'], r['gap_expected'], r['walls'], '  (cage)' if r['cage_zone'] else ''))
print('SAVED_BLEND: False')
