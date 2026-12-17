"""print_check.py - how the three parts of tl_v2.blend print: bed fit, footing, and what overhangs.

Run headless, from the project folder (reads the .blend, writes tl_v2_print_check.json, changes nothing else):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b tl_v2.blend --python analysis/print_check.py

Each part is looked at in its print position (see PARTS): head on its rear joint face with the waveguide up, body on
its mouth, rear cap on its joint face, the ring round the driver on its back.

Prior art checked: the overhang test is the one slicers and Blender's 3D-Print Toolbox use (a face whose normal
points down within a threshold angle of straight down). Thresholds: 30 degrees from level, the default of
OrcaSlicer, which Anycubic Slicer Next is built on, and 45 degrees, the usual design rule. Bed: OrcaSlicer's
published profile "Anycubic Kobra 3 Max 0.4 nozzle" (printable 426 x 420 with X 0-3 and 423-426 excluded, height
501). A slicer's own preview stays the final word; this script exists because no slicer could be run here.

What it reports per part
  fit          footprint and height against the bed, with the spare room
  footing      area on the bed, where the centre of gravity stands relative to it
  overhangs    area per threshold, split three ways:
                 from the bed  - nothing of the part (or the print film) underneath: a slicer set to
                                 'supports on build plate only' supports these
                 over the part - something of the part underneath: left alone by that setting
                 bridges       - faces with a wall on both sides no more than BRIDGE_MAX apart: print without supports
  support      volume of the columns from the bed to those overhangs (what supports would fill, before density)
"""
import bpy, bmesh, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BED = (420.0, 420.0, 500.0)
BRIDGE_MAX = 35.0                 # mm; PETG bridges this far with little sag (the rear bend's ribs are 32.5 apart)
PARTS = (('head', 'TL2_Head', Vector((0, -1, 0)), ()),
         ('body', 'TL2_Body', Vector((0, 1, 0)), ('TL2_PrintFilm',)),
         ('cap', 'TL2_RearCap', Vector((0, 1, 0)), ()),
         ('guard', 'TL2_Guard', Vector((0, 1, 0)), ()),             # driver protector: front face on the bed
         ('magnet_test', 'TL2_MagnetTest', Vector((0, -1, 0)), ()),  # piece of the head round one magnet pocket, as the head prints
         ('ring', 'TL2_Ring', Vector((0, -1, 0)), ()))             # ring round the driver: back on the bed, ES curve up


def load(names):
    bm = bmesh.new()
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob is not None:
            bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table(); bm.normal_update()
    return bm


def mass_props(bm):
    vt = 0.0; c = Vector((0, 0, 0))
    for f in bm.faces:
        a, b, d = (v.co for v in f.verts)
        v = a.dot(b.cross(d)) / 6.0
        vt += v; c += v * (a + b + d) / 4.0
    return abs(vt), c / vt


def span(tree, p, up):
    """shortest way across an overhanging face: the smaller of the wall-to-wall distances along the two level axes
    through p. Looked for 0.3, 2 and 6 mm below the face, because a ceiling that slopes a few degrees sideways is hit
    by a level ray just under it; only hits on walls count. None if a side is open."""
    best = None
    for below in (0.3, 2.0, 6.0):
        q = p - up * below
        for a in (Vector((1, 0, 0)), Vector((0, 0, 1))):
            h1, h2 = tree.ray_cast(q, a, 400.0), tree.ray_cast(q, -a, 400.0)
            if h1[0] is not None and h2[0] is not None and abs(h1[1].dot(up)) < 0.5 and abs(h2[1].dot(up)) < 0.5:
                d = h1[3] + h2[3]
                best = d if best is None else min(best, d)
    return best


def check(key, name, up, extra):
    part = load((name,))
    both = load((name,) + tuple(extra))           # the print film blocks the view from the bed
    tree = BVHTree.FromBMesh(both)
    hs = [v.co.dot(up) for v in part.verts]; bed = min(hs); height = max(hs) - bed
    xs = [v.co.x for v in part.verts]; zs = [v.co.z for v in part.verts]
    vol, cg = mass_props(part)
    con = [f for f in part.faces if f.normal.dot(up) < -0.99 and f.calc_center_median().dot(up) - bed < 0.3]
    cx = [v.co.x for f in con for v in f.verts]; cz = [v.co.z for f in con for v in f.verts]
    r = dict(fit=dict(footprint_mm=[round(max(xs) - min(xs), 1), round(max(zs) - min(zs), 1)], height_mm=round(height, 1),
                      spare_each_side_mm=[round((BED[0] - (max(xs) - min(xs))) / 2, 1), round((BED[1] - (max(zs) - min(zs))) / 2, 1)],
                      spare_height_mm=round(BED[2] - height, 1),
                      fits=max(xs) - min(xs) <= BED[0] and max(zs) - min(zs) <= BED[1] and height <= BED[2]),
             footing=dict(on_bed_cm2=round(sum(f.calc_area() for f in con) / 100, 1),
                          on_bed_x=[round(min(cx), 1), round(max(cx), 1)], on_bed_z=[round(min(cz), 1), round(max(cz), 1)],
                          cg_x=round(cg.x, 1), cg_z=round(cg.z, 1), cg_height_mm=round(cg.dot(up) - bed, 1),
                          cg_outside_footing_mm=round(max(0.0, min(cz) - cg.z, cg.z - max(cz), min(cx) - cg.x, cg.x - max(cx)), 1)),
             overhangs={})
    for label, thr in (('30', 30.0), ('45', 45.0)):
        lim = -math.cos(math.radians(thr))
        tot = dict(from_bed=0.0, over_part=0.0, bridges=0.0)
        colv = dict(from_bed=0.0, over_part=0.0)
        tall = dict(from_bed=0.0, over_part=0.0)
        spots = {}
        for f in part.faces:
            d = f.normal.dot(up); c = f.calc_center_median(); h = c.dot(up) - bed
            if d >= lim or h < 0.5:
                continue
            a = f.calc_area()
            hit = tree.ray_cast(c + f.normal * 0.02 - up * 0.02, -up, 2000.0)
            drop = h if hit[0] is None else (c - hit[0]).length
            if hit[0] is not None and drop < 1.0:
                continue                           # the roof of a groove: nothing to support
            s = span(tree, c, up)
            if s is not None and s <= BRIDGE_MAX:
                tot['bridges'] += a
                continue
            k = 'from_bed' if hit[0] is None else 'over_part'
            tot[k] += a; colv[k] += a * -d * drop; tall[k] = max(tall[k], drop)
            cell = (k, round(c.x / 40.0), round(c.dot(up) / 40.0), round(c.z / 40.0))
            sp = spots.setdefault(cell, [0.0, 0.0])
            sp[0] += a; sp[1] = max(sp[1], drop)
        big = sorted(spots.items(), key=lambda kv: -kv[1][0])[:10]
        r['overhangs'][label] = dict(
            cm2={k: round(v / 100, 1) for k, v in tot.items()},
            support_column_litres={k: round(v / 1e6, 2) for k, v in colv.items()},
            tallest_mm={k: round(v) for k, v in tall.items()},
            largest_spots=[dict(kind=k[0], x=k[1] * 40, y=round(k[2] * 40 if up.y > 0 else -k[2] * 40), z=k[3] * 40, cm2=round(v[0] / 100, 1), support_mm=round(v[1])) for k, v in big])
    part.free(); both.free()
    return r


out = {k: check(k, n, up, extra) for (k, n, up, extra) in PARTS}
json.dump(out, open(os.environ.get('TL2_PRINT_CHECK_OUT', os.path.join(HERE, 'tl_v2_print_check.json')), 'w'), indent=1)
for k, r in out.items():
    print('PRINT %s fit %s' % (k, json.dumps(r['fit'])))
    print('PRINT %s footing %s' % (k, json.dumps(r['footing'])))
    for label in ('30', '45'):
        o = r['overhangs'][label]
        print('PRINT %s overhang %s deg: cm2 %s | column litres %s | tallest %s' % (k, label, json.dumps(o['cm2']), json.dumps(o['support_column_litres']), json.dumps(o['tallest_mm'])))
        for s_ in o['largest_spots'][:(10 if label == '30' else 0)]:
            print('        ', json.dumps(s_))
