"""waveguide_bem.py - how sound leaves the printed head, ring by ring of the driver, 150 Hz to 4 kHz.

SICA's published curves were measured on a plain box. This script computes with the boundary-element method what reaches the
listener when one ring of the cone moves, for seven rings from the dome to the surround: in the printed head (flare, lip, back of
the flare, bulb), and flush in a plain box like SICA's. waveguide_gain.py then puts the rings together so that the sound in the box
is as narrow as SICA measured it, and works out what the head changes. This script is needed only after a change of shape.

Run in its own environment:  pip install bempp-cl gmsh meshio trimesh networkx scipy
  python analysis/waveguide_bem.py            (about an hour; first checks itself against a pulsating sphere)
Writes analysis/waveguide/waveguide_bem.json.

Simplified: the head is taken as round; the body under it is left out; the depth of the cone and the place of the dome are estimated;
SICA gives its box only as 18 litres, so two likely fronts are computed, and their spread shows how much that matters.

Prior art used: bempp-cl (maintained open-source BEM library, Burton-Miller formulation from its own examples), gmsh for the
mesh. AKABAK / ABEC with ATH is the usual tool for waveguides; it has no free scripting. Hornresp is one-dimensional
and knows nothing of the rim or of the sound bending round the head.
"""
import json, math, os, sys, time
import numpy as np, scipy.linalg, gmsh, trimesh
import bempp_cl.api as bempp

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'waveguide', 'waveguide_bem.json')
C, RHO = 343.0, 1.2
FREQ = np.array([150, 250, 350, 450, 550, 650, 750, 850, 950, 1050, 1200, 1350, 1500, 1650, 1800, 1950, 2100, 2250, 2400, 2600, 2800, 3000, 3300, 3600, 4000.0])
MESHES = ((1300, 26.0, 40.0), (3100, 17.0, 32.0), (9999, 14.0, 30.0))      # up to this frequency: triangle size in mm, front and back
H_DRIVER = 8.0                                       # finer on the driver, so that the rings are clean
OVERLAP = 1200                                       # computed with the first two meshes, to show that they are fine enough
ANGLES = tuple(range(0, 91, 5))
RINGS = (0, 16, 24, 32, 40, 48, 57, 68)                # radii in mm: the dome, five rings of the cone, the surround
depth = lambda r: 60 * (1 - (r - 93.5) / 130) ** 1.45 * math.exp(-0.25 * (r - 93.5) / 130)     # the documented profile, mm
# the driver, mm: (radius, towards the listener); the cone to r 57, the surround to 68, the frame to 88. Depth of the cone estimated
DRIVER = [(0, -33), (16, -36), (57, -4), (68, 0), (88, 0)]
# outside of the head: radius at each Y, from the model's section (analysis/padding/section.json), cap simplified to a round end
BACK = [(208.4, -182), (190.9, -164), (148.9, -120), (112, -83), (105.2, -70), (117.2, -55), (144.2, -25), (162.2, 5), (165, 30), (155.3, 80), (139.7, 110), (122.4, 140), (112, 170), (112, 205), (94, 225), (78, 260), (45, 287), (0, 297)]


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
    on = (c[:, 2] * 1000 > -37) & (c[:, 2] * 1000 < 0.5) & (r < 68) & (n[:, 2] > 0.1); v = np.where(on, np.clip((68 - r) / 11, 0, 1), 0.0) * n[:, 2]
    return np.stack([np.where((r >= a) & (r < b), v, 0.0) for a, b in zip(RINGS, RINGS[1:])], axis=1)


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
    z0 = depth(88.0)
    flare = [(r, z0 - depth(r)) for r in np.linspace(88, 205, 14)]
    head = DRIVER + flare[1:] + [(207.5, z0 - depth(205) - 1.0)] + [(r, -(y + 122.6)) for r, y in BACK]
    cases = {'head': (head, None, 2.5), 'box 240 x 360 front': (DRIVER, (240, 360, 290), 1.0), 'box 300 x 420 front': (DRIVER, (300, 420, 225), 1.0)}
    res = {}
    for name, (prof, box, dist) in cases.items():
        pts = np.array([[dist * math.sin(math.radians(a)), 0, dist * math.cos(math.radians(a))] for a in ANGLES]); parts = []; lo = 0
        for hi, h1, h2 in MESHES:
            m = mesh_of([(float(a), float(b)) for a, b in prof], box, h1, h2); vn = velocities(m)
            moved = (vn * m.area_faces[:, None]).sum(axis=0) * 1e4; print(name, len(m.faces), 'triangles, moving areas cm2:', np.round(moved, 1).tolist(), flush=True)
            fs = [f for f in FREQ if lo < f <= hi] + ([OVERLAP] if len(parts) == 1 else [])
            parts.append(radiate(m, vn, fs, pts, name) * dist); lo = hi
        print(name, 'coarse against fine mesh at %d Hz, whole cone, dB:' % OVERLAP, np.round(20 * np.log10(np.abs(parts[1][-1].sum(0) / parts[0][-1].sum(0))), 2).tolist())
        # without the travel time to the listener; 1 = what 122.7 cm2 moving at 1 m/s would give as a small source in an endless wall
        p = np.concatenate([parts[0], parts[1][:-1], parts[2]]) * np.exp(-2j * math.pi * FREQ * dist / C)[:, None, None] / (-1j * FREQ * RHO * 122.7e-4)[:, None, None]
        res[name] = dict(re=np.round(p.real, 5).tolist(), im=np.round(p.imag, 5).tolist())
    json.dump(dict(note='result[case].re/im[frequency][ring][angle]: sound pressure x distance for 1 m/s of one ring, relative to 122.7 cm2 moving at 1 m/s as a small source in an endless wall, '
                        'travel time to the listener taken out; head heard at 2.5 m, boxes at 1 m; time factor exp(-i w t), so a later sound has a larger angle',
                   sphere_check='within 0.03 dB of the exact solution, also at an inner resonance', freq_hz=FREQ.tolist(), angles_deg=ANGLES, ring_radii_mm=RINGS, result=res), open(OUT, 'w'))
    print('written', OUT)
