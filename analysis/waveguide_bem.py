"""waveguide_bem.py - how sound leaves the printed head, ring by ring of the driver, 150 Hz to 4 kHz.

SICA's published curves were measured on a plain box. This script computes with the boundary-element method what reaches the
listener when one ring of the driver moves, for seven rings from the tweeter's dome to the surround: in the printed head (es240: four
petals on the ES curve, with the ring round the driver), in the head of 2026-12-13 (petals: the same outline on the earlier curve, from the
frame's edge at r 88) and in the head with the round edge before that (for comparison), and flush in a plain box like SICA's.
waveguide_gain.py then puts the rings together and works out what the head changes. This script is needed only after a change of shape.

Run in its own environment:  pip install bempp-cl gmsh meshio trimesh networkx scipy rtree
  python analysis/waveguide_bem.py            (some hours; first checks itself against a pulsating sphere)
  python analysis/waveguide_bem.py es240      (one case only; the others stay as they are in the file)
Writes analysis/waveguide/waveguide_bem.json.

Simplified: the body under the head is left out, and with it the flat that is cut into the bulb for it. The cone's curve is read off SICA's drawing,
the surround and the tweeter's housing are taken from the photograph. SICA gives its box only as 18 litres, so two likely fronts are computed,
and their spread shows how much that matters.

Prior art used: bempp-cl (maintained open-source BEM library, Burton-Miller formulation from its own examples), gmsh for the
mesh. AKABAK / ABEC with ATH is the usual tool for waveguides; it has no free scripting. Hornresp is one-dimensional
and knows nothing of the rim or of the sound bending round the head.
"""
import json, math, os, sys, time
import numpy as np, scipy.linalg, gmsh, trimesh
import bempp_cl.api as bempp

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); import es_profile as es
OUT = os.path.join(HERE, 'analysis', 'waveguide', 'waveguide_bem.json')
C, RHO = 343.0, 1.2
FREQ = np.array([150, 250, 350, 450, 550, 650, 750, 850, 950, 1050, 1200, 1350, 1500, 1650, 1800, 1950, 2100, 2250, 2325, 2400, 2600, 2800, 3000, 3300, 3600, 4000.0])
MESHES = ((1300, 26.0, 40.0), (3100, 17.0, 32.0), (9999, 14.0, 30.0))      # up to this frequency: triangle size in mm, front and back
H_DRIVER = 8.0                                       # finer on the driver, so that the rings are clean
OVERLAP = 1200                                       # computed with the first two meshes, to show that they are fine enough
ANGLES = tuple(range(0, 91, 5))
AZIMUTHS = {'side': 0, 'diagonal': 45, 'up': 90}     # the petal head is not round, so it is heard in three directions; 'side' is used for the seat
RINGS = ((0, 13), (18, 24.6), (24.6, 30.07), (30.07, 39.1), (39.1, 45.01), (45.01, 55), (55, 71))      # radii in mm: the dome, five rings of the cone, the surround
depth = lambda r: 60 * (1 - (r - 93.5) / 130) ** 1.45 * math.exp(-0.25 * (r - 93.5) / 130)     # the documented profile, mm
# the driver, mm: (radius, towards the listener): dome, its housing, cone, double-roll surround, frame
DRIVER = [(0, -25), (7, -26), (13, -28.5), (18, -28), (24.6, -20.1), (30.07, -16.64), (35, -13.5), (39.1, -11.57), (45, -8.8), (55, -5), (59, 0), (63, -4), (67, 0), (71, -4), (75, 0), (88, 0)]
# outside of the head with the round edge: radius at each Y, from the model's section, cap simplified to a round end
BACK = [(208.4, -182), (190.9, -164), (148.9, -120), (112, -83), (105.2, -70), (117.2, -55), (144.2, -25), (162.2, 5), (165, 30), (155.3, 80), (139.7, 110), (122.4, 140), (112, 170), (112, 205), (94, 225), (78, 260), (45, 287), (0, 297)]
# the petals, as in build_tl_v2.py: outline, bent edge, waist and ribs; z = -(Y + 122.6), towards the listener
RIM_LO, RIM_HI, BEND_W, BEND_R, EDGE_T = 160.0, 240.0, 45.0, 50.0, 5.0
Z0, FINE = depth(88.0), np.linspace(0, 2 * np.pi, 1440, endpoint=False)
# per head: waist cone z = waist + r (WAIST_C), foot of each rib's cone (r, z) (RIB_FOOT), height at which the petals' backs join the rest of
# the bulb (Y_FIX). es240 is the build since 2026-12-17; petals is the head of 2026-12-13 (build_tl_v2.py at d7d14d6)
HEADS = {'petals': dict(waist=-(28.7 + 122.6), foot=(125.9, -(-39.0 + 122.6)), seam=-(-28.0 + 122.6), es=False),
         'es240': dict(waist=-(46.3 + 122.6), foot=(125.9, -(-14.1 + 122.6)), seam=-(-3.0 + 122.6), es=True)}
outline = lambda ph: RIM_LO + (RIM_HI - RIM_LO) * (0.5 - 0.5 * np.cos(4 * ph))


def mesh_of(profile, box, h_front, h_back):
    """triangles (vertices in m, listener towards +z) of the revolved profile, or of the driver in a box (w, h, d) in mm"""
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); occ = gmsh.model.occ
    pts = [occ.addPoint(r, 0, z) for r, z in profile]
    lines = [occ.addLine(a, b) for a, b in zip(pts, pts[1:])]
    occ.revolve([(1, l) for l in lines], 0, 0, 0, 0, 0, 1, 2 * math.pi)
    if box:
        bw, bh, bd = box; x0, y0 = -bw / 2, -(bh - bw / 2 - 5)               # driver in the upper half, as usual
        c = [occ.addPoint(x, y, z) for z in (0, -bd) for x, y in ((x0, y0), (x0 + bw, y0), (x0 + bw, y0 + bh), (x0, y0 + bh))]
        e = lambda i, j: occ.addLine(c[i], c[j])
        f = [e(0, 1), e(1, 2), e(2, 3), e(3, 0)]; k = [e(4, 5), e(5, 6), e(6, 7), e(7, 4)]; s = [e(i, i + 4) for i in range(4)]
        ring = occ.addCircle(0, 0, 0, profile[-1][0])
        occ.addPlaneSurface([occ.addCurveLoop(f), occ.addCurveLoop([ring])]); occ.addPlaneSurface([occ.addCurveLoop(k)])
        for i in range(4):
            occ.addPlaneSurface([occ.addCurveLoop([f[i], s[(i + 1) % 4], k[i], s[i]])])
    occ.removeAllDuplicates(); occ.synchronize()
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0); gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0)
    fld = gmsh.model.mesh.field; fld.add('MathEval', 1); fld.setString(1, 'F', '%g + %g * (0.5 - 0.5 * tanh((z + 60) / 25)) - %g * (0.5 - 0.5 * tanh((sqrt(x^2 + y^2) - 76) / 5)) * (0.5 + 0.5 * tanh((z + 50) / 4))' % (h_front, h_back - h_front, h_front - H_DRIVER)); fld.setAsBackgroundMesh(1)
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes(); tri = np.concatenate([t[0] for t in [gmsh.model.mesh.getElements(2, g[1])[2] for g in gmsh.model.getEntities(2)] if len(t)])
    gmsh.finalize()
    pos = {int(i): n for n, i in enumerate(ids)}
    m = trimesh.Trimesh(np.array(xyz).reshape(-1, 3) / 1000, np.array([pos[int(i)] for i in tri]).reshape(-1, 3), process=True)
    m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices(); m.merge_vertices(); trimesh.repair.fix_normals(m)
    assert m.is_watertight and m.volume > 0, (m.is_watertight, m.volume)
    return m


def front_z(x, y, head='es240'):
    """driver, the head's curve (es240: es_profile from the frame's edge at r 75, over ring and head; petals: the documented curve from r 88),
    and the edge bent back along the outline"""
    r = np.hypot(x, y); pr, pz = zip(*DRIVER); t = np.linspace(0, 2 * np.pi, 2880, endpoint=False); ox, oy = outline(t) * np.cos(t), outline(t) * np.sin(t)
    d = np.array([np.hypot(ox - a, oy - b).min() for a, b in zip(x, y)]); u = np.clip(BEND_W - d, 0, BEND_W)
    if HEADS[head]['es']: r0 = es.R_S; wg = es.height(np.maximum(r, r0))
    else: r0 = 88.0; q = np.minimum(r, 223.5); wg = Z0 - 60 * (1 - (q - 93.5) / 130) ** 1.45 * np.exp(-0.25 * (q - 93.5) / 130)
    inside = r < r0 if HEADS[head]['es'] else r <= r0
    return np.where(inside, np.interp(r, pr, pz), wg - np.clip((r - r0) / 20, 0, 1) * (BEND_R - np.sqrt(BEND_R ** 2 - u * u)))


def back_lines(head, n=360, k=121):
    """outside of the head behind the petals, one line for each of n directions: from the bulb at height SEAM forward to where the waist cone or
    the rib meets it, then along these out to the outline. Returned as length of each line and k points (r, z) evenly along it"""
    br, bz = np.array([(r, -(y + 122.6)) for r, y in BACK[3:]], float).T; bulb = lambda z: np.interp(z, bz[::-1], br[::-1])
    WAIST, FOOT, SEAM = HEADS[head]['waist'], HEADS[head]['foot'], HEADS[head]['seam']
    t = np.arange(n) * 2 * np.pi / n; R = outline(t); rimz = front_z(R * np.cos(t), R * np.sin(t), head); a = np.mod(t, np.pi / 2) - np.pi / 4; length, pts = [], []
    for i in range(n):
        rib = lambda r: FOOT[1] + np.sqrt(np.maximum(r * r + FOOT[0] ** 2 - 2 * r * FOOT[0] * np.cos(a[i]), 0))
        x, y = np.cos(t[i]), np.sin(t[i]); ox, oy = outline(FINE) * np.cos(FINE), outline(FINE) * np.sin(FINE)
        h = lambda r: np.maximum(np.minimum(WAIST + r, rib(r)), rimz[i] - EDGE_T - 2 * np.array([np.hypot(ox - q * x, oy - q * y).min() for q in np.atleast_1d(r)]))
        z = np.arange(SEAM, -39.0, 0.5); rb = bulb(z); j = int(np.argmax(h(rb) <= z)); assert j > 0, i
        r2 = np.linspace(rb[j], R[i], 80); L = np.array(list(zip(rb[:j], z[:j])) + list(zip(r2, h(r2)))); L[-1, 1] = rimz[i]
        s = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(L, axis=0).T)))); q = np.linspace(0, s[-1], k); length.append(s[-1]); pts.append(np.stack((np.interp(q, s, L[:, 0]), np.interp(q, s, L[:, 1])), 1))
    return np.array(length), np.array(pts), float(bulb(SEAM))


def split_long(m, limit):
    """halve every edge longer than limit(height) until none is left; neighbours are cut along, so the skin stays closed"""
    V, F = m.vertices * 1000, m.faces
    for _ in range(12):
        E = np.sort(F[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); U, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
        L = np.linalg.norm(V[U[:, 0]] - V[U[:, 1]], axis=1); lead = np.zeros(len(U), bool); lead[inv[np.arange(len(F)), L[inv].argmax(1)]] = True
        cut = (L > limit((V[U[:, 0], 2] + V[U[:, 1], 2]) / 2)) & lead                     # only the longest edge of a triangle, so no slivers appear
        if not cut.any(): break
        mid = np.full(len(U), -1); mid[cut] = len(V) + np.arange(cut.sum()); V = np.vstack((V, (V[U[cut, 0]] + V[U[cut, 1]]) / 2)); new = []
        for (a, b, c), e in zip(F, inv):
            x, y, z = mid[e].tolist(); n = (x >= 0) + (y >= 0) + (z >= 0)                 # new points on ab, bc, ca
            if n == 0: new.append((a, b, c))
            elif n == 3: new += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            else:
                while not (x >= 0 and (n == 1 or y >= 0)): a, b, c, x, y, z = b, c, a, y, z, x
                new += [(a, x, c), (x, b, c)] if n == 1 else [(x, b, y), (a, x, y), (a, y, c)]
        F = np.array(new)
    return trimesh.Trimesh(V / 1000, F, process=False)


def flat(surface, size, limit):
    """triangles of one flat drawing made by surface(occ) -> (surfaces, rim curve); points, triangles and the rim's points"""
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ; S, rim = surface(o)
    gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0); gmsh.option.setNumber('Mesh.MeshSizeMax', limit); gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0 if size else 1)
    if size: f = gmsh.model.mesh.field; f.add('MathEval', 1); f.setString(1, 'F', size); f.setAsBackgroundMesh(1)
    gmsh.model.mesh.generate(2); ids, xyz, _ = gmsh.model.mesh.getNodes(); P = np.array(xyz).reshape(-1, 3); pos = {int(i): n for n, i in enumerate(ids)}
    T = np.concatenate([np.array([pos[int(i)] for i in gmsh.model.mesh.getElements(2, s)[2][0]]).reshape(-1, 3) for s in S])
    edge = P[[pos[int(i)] for i in gmsh.model.mesh.getNodes(1, rim, includeBoundary=True)[0]]] if rim else None; gmsh.finalize()
    u, inv = np.unique(T, return_inverse=True); return P[u], inv.reshape(-1, 3), edge


def petal_mesh(h_front, h_back, head='es240'):
    """the head with petals, in three pieces that share their edge points: the front, lifted from a flat drawing of the outline; the back, rolled out
    flat along back_lines() and folded up again; the rest of bulb and cap as a body of revolution"""
    def front(o):
        ph = np.linspace(0, 2 * np.pi, 72, endpoint=False); p = [o.addPoint(float(a * math.cos(t)), float(a * math.sin(t)), 0) for a, t in zip(outline(ph), ph)]; out = o.addSpline(p + [p[0]])
        L = [o.addCurveLoop([o.addCircle(0, 0, 0, r)]) for r, _ in DRIVER[1:]]
        S = [o.addPlaneSurface([L[0]])] + [o.addPlaneSurface([b, a]) for a, b in zip(L, L[1:])] + [o.addPlaneSurface([o.addCurveLoop([out]), L[-1]])]; o.synchronize(); return S, out
    F, Ft, rim = flat(front, '%g - %g * (0.5 - 0.5 * tanh((sqrt(x^2 + y^2) - 80) / 6))' % (h_front, h_front - H_DRIVER), h_front)
    F[:, 2] = front_z(F[:, 0], F[:, 1], head); SEAM = HEADS[head]['seam']
    length, pts, jr = back_lines(head); n = len(length); around = int(round(2 * np.pi * jr / h_back * 1.2)); ang = np.round(np.arctan2(rim[:, 1], rim[:, 0]) % (2 * np.pi), 9); ang = np.unique(np.where(2 * np.pi - ang < 1e-6, 0.0, ang))
    reach = lambda t: np.interp(t % (2 * np.pi), np.arange(n + 1) * 2 * np.pi / n, np.append(length, length[0]))
    def back(o):
        p = [o.addPoint(float((jr + a) * math.cos(t)), float((jr + a) * math.sin(t)), 0) for a, t in zip(reach(ang), ang)]; e = [o.addLine(a, b) for a, b in zip(p, p[1:] + p[:1])]; c = o.addCircle(0, 0, 0, jr)
        S = o.addPlaneSurface([o.addCurveLoop(e), o.addCurveLoop([c])]); o.synchronize(); [gmsh.model.mesh.setTransfiniteCurve(x, 2) for x in e]; gmsh.model.mesh.setTransfiniteCurve(c, around + 1); return [S], None
    B, Bt, _ = flat(back, None, h_back * 0.8); t = np.arctan2(B[:, 1], B[:, 0]) % (2 * np.pi); rho = np.hypot(B[:, 0], B[:, 1]); s = np.clip((rho - jr) / reach(t), 0, 1)
    i = t / (2 * np.pi) * n; i0 = np.floor(i).astype(int) % n; f = (i - np.floor(i))[:, None]; q = s * (pts.shape[1] - 1); q0 = np.minimum(q.astype(int), pts.shape[1] - 2); g = (q - q0)[:, None]
    at = lambda m: pts[m % n, q0] * (1 - g) + pts[m % n, q0 + 1] * g; rz = at(i0) * (1 - f) + at(i0 + 1) * f; rz[s > 1 - 1e-6, 0] = outline(t[s > 1 - 1e-6]); B = np.stack((rz[:, 0] * np.cos(t), rz[:, 0] * np.sin(t), rz[:, 1]), 1)
    on = np.where(s > 1 - 1e-6)[0]; near = np.hypot(B[on, None, 0] - rim[None, :, 0], B[on, None, 1] - rim[None, :, 1]); assert near.min(1).max() < 0.5, near.min(1).max()
    B[on, :2] = rim[near.argmin(1), :2]; B[on, 2] = front_z(B[on, 0], B[on, 1], head)                               # exactly the front's edge points
    def rest(o):
        bp = [o.addPoint(float(r), 0, float(z)) for r, z in [(jr, SEAM)] + [(r, -(y + 122.6)) for r, y in BACK if -(y + 122.6) < SEAM - 0.5]]
        rev = o.revolve([(1, o.addLine(a, b)) for a, b in zip(bp, bp[1:])], 0, 0, 0, 0, 0, 1, 2 * math.pi); o.synchronize()
        for _, c in gmsh.model.getEntities(1):
            x = gmsh.model.getBoundingBox(1, c)
            if abs(x[2] - SEAM) < 0.1 and abs(x[5] - SEAM) < 0.1: gmsh.model.mesh.setTransfiniteCurve(c, around + 1)
        return [e[1] for e in rev if e[0] == 2], None
    R, Rt, _ = flat(rest, '%g' % h_back, h_back)
    m = trimesh.Trimesh(np.vstack((F, B, R)) / 1000, np.vstack((Ft, Bt + len(F), Rt + len(F) + len(B))), process=False); m.merge_vertices(digits_vertex=6); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    trimesh.repair.fix_normals(m); m = split_long(m, lambda z: np.where(z > -100, h_front * 1.6, h_back * 1.6)); trimesh.repair.fix_normals(m)
    assert m.is_watertight and m.volume > 0, (m.is_watertight, m.volume)
    return m


def check_against_print(m, head):
    """the simulated head is the one in the files that get printed, head and ring: how far its corners lie from them (the magnet pockets are not
    simulated). Only for es240: the files hold the build since 2026-12-17 (petals was checked against those of d7d14d6 on 2026-12-13)"""
    if head != 'es240': print(head, ': the print files hold another head, not checked'); return
    A = os.path.join(HERE, 'assembly_tl_v2', 'parts'); s = trimesh.util.concatenate([trimesh.load(os.path.join(A, n)) for n in ('TL2_Head.stl', 'TL2_Ring.stl')])
    V = s.vertices; s = trimesh.Trimesh(np.stack((V[:, 0], V[:, 2] - 477.6, -(V[:, 1] + 122.6)), 1), s.faces)
    v = m.vertices * 1000; r = np.hypot(v[:, 0], v[:, 1]); re = outline(np.arctan2(v[:, 1], v[:, 0])); up = v[:, 2] > -30; fz = front_z(v[:, 0], v[:, 1], head)
    for name, k, share, worst in (('front face', (r > es.R_S + 1) & (r < re - 1) & up & (v[:, 2] > fz - 1), 100, 0.6), ('back of the petals', (r > 140) & (r < re - 12) & (v[:, 2] > -60) & (v[:, 2] < fz - 8), 90, 3.0)):
        d = trimesh.proximity.closest_point(s, v[k])[1]; q = np.percentile(d, share); print('%s: %d points, %.2f mm from the printed shape on average, %d %% of them at most %.2f' % (name, k.sum(), d.mean(), share, q)); assert q < worst, name


def radiate(m, vn, freqs, where, label=''):
    """pressure at the points `where` (n, 3) for the normal velocities vn (one column per source); Burton-Miller, time factor exp(-i w t)"""
    grid = bempp.Grid(m.vertices.T.copy(), m.faces.T.astype('uint32').copy()); p1 = bempp.function_space(grid, 'P', 1); d0 = bempp.function_space(grid, 'DP', 0)
    b = bempp.operators.boundary; I11, I01 = (np.asarray(b.sparse.identity(s, p1, p1).weak_form().to_dense()) for s in (p1, d0))
    out = []
    for fq in freqs:
        t = time.time(); k = 2 * math.pi * fq / C; al = 1j / k; H = b.helmholtz
        q = 1j * 2 * math.pi * fq * RHO * vn
        A = 0.5 * I11 - H.double_layer(p1, p1, p1, k).weak_form().to_dense() + al * H.hypersingular(p1, p1, p1, k).weak_form().to_dense()
        R = -np.asarray(H.single_layer(d0, p1, p1, k).weak_form().to_dense() + al * (0.5 * I01 + H.adjoint_double_layer(d0, p1, p1, k).weak_form().to_dense()))
        u = scipy.linalg.solve(np.asarray(A), R @ q); pot = bempp.operators.potential.helmholtz; D, V = pot.double_layer(p1, where.T, k), pot.single_layer(d0, where.T, k)
        p = np.array([(D * bempp.GridFunction(p1, coefficients=u[:, n]) - V * bempp.GridFunction(d0, coefficients=q[:, n]))[0] for n in range(q.shape[1])])
        out.append(p); print('%s %5.0f Hz  %d unknowns  %.0f s' % (label, fq, p1.global_dof_count, time.time() - t), flush=True)
    return np.array(out)                                             # frequency, source, point


def velocities(m):
    """one source per ring, 1 m/s along z (the surround less and less towards its outer edge)"""
    c = m.triangles_center; r = np.hypot(c[:, 0], c[:, 1]) * 1000; n = m.face_normals
    on = (c[:, 2] * 1000 > -30) & (c[:, 2] * 1000 < 0.6) & (r < 71) & (n[:, 2] > 0.05); v = np.where(on, np.clip((71 - r) / 16, 0, 1), 0.0) * n[:, 2]
    return np.stack([np.where((r >= a) & (r < b), v, 0.0) for a, b in RINGS], axis=1)


def check_sphere():
    m = trimesh.creation.icosphere(subdivisions=3, radius=0.1); a = 0.1; worst = 0
    f_in = C / (2 * a)                                               # an inner resonance, where the plain method fails
    for fq in (500.0, f_in):
        k = 2 * math.pi * fq / C; R = 1.0
        ref = RHO * C * (-1j * k * a) / (1 - 1j * k * a) * a / R * np.exp(1j * k * (R - a))
        got = radiate(m, np.ones((len(m.faces), 1)), [fq], np.array([[0, 0, R]]), 'sphere')[0][0][0]
        print('sphere %.0f Hz: computed / exact = %.3f, phase %.1f deg' % (fq, abs(got / ref), math.degrees(np.angle(got / ref)))); worst = max(worst, abs(20 * math.log10(abs(got / ref))))
    assert worst < 0.5, worst


if __name__ == '__main__':
    check_sphere()
    if 'check' in sys.argv: sys.exit()
    flare = [(r, Z0 - depth(r)) for r in np.linspace(88, 205, 14)]
    head = DRIVER + flare[1:] + [(207.5, Z0 - depth(205) - 1.0)] + [(r, -(y + 122.6)) for r, y in BACK]
    cases = {'es240': (None, None, 2.5), 'petals': (None, None, 2.5), 'round edge': (head, None, 2.5), 'box 240 x 360 front': (DRIVER, (240, 360, 290), 1.0), 'box 300 x 420 front': (DRIVER, (300, 420, 225), 1.0)}
    want = [c for c in cases if any(c.startswith(a) for a in sys.argv[1:])] or list(cases)
    for name in want:
        prof, box, dist = cases[name]; azs = AZIMUTHS if prof is None else {'side': 0}; parts = []; lo = 0
        pts = np.array([[math.sin(math.radians(a)) * math.cos(math.radians(z)), math.sin(math.radians(a)) * math.sin(math.radians(z)), math.cos(math.radians(a))] for z in azs.values() for a in ANGLES]) * dist
        for hi, h1, h2 in MESHES:
            m = petal_mesh(h1, h2, name) if prof is None else mesh_of([(float(a), float(b)) for a, b in prof], box, h1, h2); vn = velocities(m)
            if prof is None: check_against_print(m, name)
            moved = (vn * m.area_faces[:, None]).sum(axis=0) * 1e4; print(name, len(m.faces), 'triangles, moving areas cm2:', np.round(moved, 1).tolist(), flush=True)
            fs = [f for f in FREQ if lo < f <= hi] + ([OVERLAP] if len(parts) == 1 else [])
            parts.append(radiate(m, vn, fs, pts, name) * dist); lo = hi
        print(name, 'coarse against fine mesh at %d Hz, whole cone, dB:' % OVERLAP, np.round(20 * np.log10(np.abs(parts[1][-1].sum(0) / parts[0][-1].sum(0))), 2).tolist())
        # without the travel time to the listener; 1 = what 122.7 cm2 moving at 1 m/s would give as a small source in an endless wall
        p = np.concatenate([parts[0], parts[1][:-1], parts[2]]) * np.exp(-2j * math.pi * FREQ * dist / C)[:, None, None] / (-1j * FREQ * RHO * 122.7e-4)[:, None, None]
        new = {name if z == 'side' else name + ', ' + z: dict(re=np.round(q.real, 5).tolist(), im=np.round(q.imag, 5).tolist()) for z, q in zip(azs, np.split(p, len(azs), axis=2))}
        head_ = dict(note='result[case].re/im[frequency][ring][angle]: sound pressure x distance for 1 m/s of one ring, relative to 122.7 cm2 moving at 1 m/s as a small source in an endless wall, '
                          'travel time to the listener taken out; heads heard at 2.5 m, boxes at 1 m; time factor exp(-i w t), so a later sound has a larger angle. es240 (the build since 2026-12-17) and petals (2026-12-13): to the side; also diagonally and upwards',
                     sphere_check='within 0.03 dB of the exact solution, also at an inner resonance', freq_hz=FREQ.tolist(), angles_deg=ANGLES, ring_radii_mm=RINGS)
        old = json.load(open(OUT)) if os.path.exists(OUT) else {}
        same = all(json.loads(json.dumps(head_[k])) == old.get(k) for k in ('freq_hz', 'angles_deg', 'ring_radii_mm'))      # results of another grid are dropped
        json.dump(dict(head_, result=dict(old['result'] if same else {}, **new)), open(OUT, 'w')); print('written', name, OUT, flush=True)
