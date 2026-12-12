"""bulb_airflow.py - how much the rockwool in the cage resists the air at low frequencies, with the sides open.

Run after analysis/section_outline.py, with ordinary Python (numpy, scipy):
  python analysis/bulb_airflow.py      (about one minute; writes analysis/padding/airflow.json)
tl_v2_acoustic.py takes the cage's resistance from that file.

Method: slow, small air movements in and around a porous body obey grad p = -(sigma + j w rho) u, with no net flow out of any
cell. Solved on a 1.5 mm grid in the plane of the axis, the bulb taken as round (its mean radius from section.json).
Air enters behind the driver's basket (Y -90) and leaves well behind the cage (Y 138); the magnet is solid. The result is
the resistance ADDED to the same bulb without any wool. Cage bars, ribs and the fleece are left out.

Prior art checked: Darcy's law with the air's inertia, the low-frequency limit of the rigid-frame model (textbook);
FEM tools (Akabak, FreeFEM, openCFS) would do the same on this geometry - scipy's sparse solver needs no extra program.
"""
import json, math, os
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAD = os.path.join(HERE, 'analysis', 'padding')
HOOKS = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))['cage_hooks']
B = np.array(json.load(open(os.path.join(PAD, 'section.json')))['bulb'])
bulb = lambda y: np.interp(y, B[:, 0], np.sqrt((B[:, 1:] ** 2).mean(axis=1)))
RHO = 1.2
WOOL = 8000.0                                        # flow resistivity, Pa s/m2: Sonorock 035 (data sheet: 8 000 or more)
Y_IN, Y_OUT = -90.0, 138.0
R_MAG, MAG = 51.0, (-77.6, -43.6)                    # the driver's magnet
Y_RIM, Y_TIP = HOOKS['cage_rim_y'], HOOKS['cage_tip_y']; R_RIM = float(bulb(Y_RIM))   # the cage: widest end and point
cone = lambda y: 2.0 + (R_RIM - 2.0) * (Y_TIP - y) / (Y_TIP - Y_RIM)
Y_WOOL = round(HOOKS['eyes_at_y'] + 3.8, 1)          # front face of the rockwool, just behind the eyes of the cage hooks
H = 1.5
y, r = np.arange(Y_IN + H / 2, Y_OUT, H), np.arange(H / 2, 160, H)
YY, RR = np.meshgrid(y, r, indexing='ij')
AIR = (RR < bulb(YY)) & ~((RR < R_MAG) & (YY > MAG[0]) & (YY < MAG[1])) & ~((YY < MAG[0]) & (RR > 72.0))
IN_CAGE = (YY > Y_RIM) & (YY < Y_TIP) & (RR < cone(YY))
FREQ = (20.0, 50.0, 100.0, 200.0)


def impedance(sigma, fq):
    """pressure difference / volume flow between the two end planes, Pa s/m3"""
    g = AIR / (sigma + 2j * math.pi * fq * RHO); h = H / 1000; R = RR / 1000
    n = int(AIR.sum()); N = -np.ones(AIR.shape, int); N[AIR] = np.arange(n)
    I, J, V, D, b = [], [], [], np.zeros(n, complex), np.zeros(n, complex)

    def link(p, q, area):
        m = (N[p] >= 0) & (N[q] >= 0); i, j = N[p][m], N[q][m]
        c = 2 * g[p][m] * g[q][m] / (g[p][m] + g[q][m]) * area[m] / h
        I.extend((i, j)); J.extend((j, i)); V.extend((-c, -c)); np.add.at(D, i, c); np.add.at(D, j, c)

    a = slice(None); ring = 2 * math.pi * R * h
    link((slice(0, -1), a), (slice(1, None), a), ring[:-1])
    link((a, slice(0, -1)), (a, slice(1, None)), (2 * math.pi * (R + h / 2) * h)[:, :-1])
    i = N[0][AIR[0]]; ci = 2 * g[0][AIR[0]] * ring[0][AIR[0]] / h; D[i] += ci; b[i] = ci
    o = N[-1][AIR[-1]]; D[o] += 2 * g[-1][AIR[-1]] * ring[-1][AIR[-1]] / h
    M = sp.csc_matrix((np.concatenate(V + [D]), (np.concatenate(I + [np.arange(n)]), np.concatenate(J + [np.arange(n)]))), shape=(n, n))
    p = sla.spsolve(M, b)
    return 1 / np.sum(ci * (1 - p[i]))


cases = {
    'chosen: wool on the cage hooks, sides open': IN_CAGE & (YY > Y_WOOL),
    'cage full of wool up to its rim': IN_CAGE,
    'cage full, and a ring of wool round the magnet': IN_CAGE | ((YY > -73) & (YY <= Y_RIM) & (RR > 54))}
out = {}
ref = [impedance(np.zeros(AIR.shape), q) for q in FREQ]
for name, where in cases.items():
    z = [impedance(np.where(where & AIR, WOOL, 0.0), q) - z0 for q, z0 in zip(FREQ, ref)]
    out[name] = {'%g Hz' % q: [round(v.real), round(v.imag)] for q, v in zip(FREQ, z)}
    print('%-50s' % name, out[name])
r0 = cone(Y_WOOL); slant = math.hypot(R_RIM - r0, Y_WOOL - Y_RIM); area = math.pi * (R_RIM + r0) * slant / 100
geo = dict(wool_front_d_mm=round(2 * r0), open_ring_cm2=round(area), open_ring_over_pipe=round(area / (math.pi * 8.75 ** 2), 2))
print(geo)
json.dump(dict(unit='Pa s/m3, real and imaginary part, added to the bulb without wool', wool_pa_s_m2=WOOL,
               y_wool=Y_WOOL, geometry=geo, added_impedance=out), open(os.path.join(PAD, 'airflow.json'), 'w'), indent=1)
