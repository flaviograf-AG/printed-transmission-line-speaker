# READ-ONLY inspection. Never saves the .blend.
import bpy, bmesh, json, sys, math
from mathutils import Vector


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

