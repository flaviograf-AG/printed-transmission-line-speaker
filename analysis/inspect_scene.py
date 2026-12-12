# READ-ONLY inspection. Never saves the .blend.
import bpy, bmesh, json, sys, math
from mathutils import Vector

out_path = sys.argv[sys.argv.index('--') + 1]
res = {'file': bpy.data.filepath, 'unit_scale': bpy.context.scene.unit_settings.scale_length,
       'objects': []}

def loops_from_cut(bm, geom_cut):
    edges = [e for e in geom_cut if isinstance(e, bmesh.types.BMEdge)]
    adj = {}
    for e in edges:
        a, b = e.verts
        adj.setdefault(a.index, []).append(b.index)
        adj.setdefault(b.index, []).append(a.index)
    co = {v.index: v.co.copy() for e in edges for v in e.verts}
    seen = set()
    loops = []
    for start in adj:
        if start in seen:
            continue
        loop = [start]
        seen.add(start)
        cur = start
        prev = None
        closed = False
        while True:
            nxts = [n for n in adj[cur] if n != prev]
            nxt = None
            for n in nxts:
                if n == start and len(loop) > 2:
                    closed = True
                    break
                if n not in seen:
                    nxt = n
                    break
            if closed or nxt is None:
                break
            loop.append(nxt)
            seen.add(nxt)
            prev, cur = cur, nxt
        loops.append((closed, [co[i] for i in loop]))
    return loops

def area2d(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a / 2.0

def slice_obj(obj, axis, pos):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    no = Vector((0, 0, 0)); no[axis] = 1.0
    co = Vector((0, 0, 0)); co[axis] = pos
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                               plane_co=co, plane_no=no, clear_inner=False, clear_outer=False)
    loops = loops_from_cut(bm, r['geom_cut'])
    o = []
    ax = [i for i in range(3) if i != axis]
    for closed, pts in loops:
        p2 = [(p[ax[0]], p[ax[1]]) for p in pts]
        a = area2d(p2) if len(p2) > 2 else 0.0
        cx = sum(p[0] for p in p2) / len(p2)
        cy = sum(p[1] for p in p2) / len(p2)
        xs = [p[0] for p in p2]; ys = [p[1] for p in p2]
        o.append({'closed': closed, 'n': len(p2), 'area': abs(a), 'c': [cx, cy],
                  'bb': [min(xs), max(xs), min(ys), max(ys)], 'pts': p2})
    bm.free()
    return o

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.data.objects:
    d = {'name': o.name, 'type': o.type, 'hidden': o.hide_get() if o.name in bpy.context.view_layer.objects else None,
         'hide_viewport': o.hide_viewport, 'loc': list(o.location), 'scale': list(o.scale), 'dims': list(o.dimensions)}
    if o.type == 'MESH':
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        d['verts'] = len(bm.verts); d['faces'] = len(bm.faces)
        d['nonmanifold_edges'] = sum(1 for e in bm.edges if not e.is_manifold)
        d['boundary_edges'] = sum(1 for e in bm.edges if e.is_boundary)
        try:
            d['volume'] = bm.calc_volume(signed=True)
        except Exception as ex:
            d['volume'] = str(ex)
        d['area'] = sum(f.calc_area() for f in bm.faces)
        xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
        if xs:
            d['bbox'] = [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]
        d['modifiers'] = [m.type for m in o.modifiers]
        bm.free()
    res['objects'].append(d)

# main object = biggest mesh by vertex count
main = max(meshes, key=lambda o: len(o.data.vertices))
res['main'] = main.name
bb = [d for d in res['objects'] if d['name'] == main.name][0]['bbox']
span = max(bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4])
step = span / 48.0
res['step'] = step
res['slice_x0'] = slice_obj(main, 0, (bb[0] + bb[1]) / 2.0)
res['slices_y'] = []
y = bb[2] + step / 2
while y < bb[3]:
    res['slices_y'].append({'pos': y, 'loops': [{k: v for k, v in l.items() if k != 'pts'} for l in slice_obj(main, 1, y)]})
    y += step
res['slices_z'] = []
z = bb[4] + step / 2
while z < bb[5]:
    res['slices_z'].append({'pos': z, 'loops': [{k: v for k, v in l.items() if k != 'pts'} for l in slice_obj(main, 2, z)]})
    z += step

with open(out_path, 'w') as f:
    json.dump(res, f)
print('WROTE', out_path)
