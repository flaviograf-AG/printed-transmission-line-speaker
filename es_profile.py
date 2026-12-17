"""es_profile.py - the waveguide's curve (ES, "spiral exponential"), in one place.

The build (build_tl_v2.py), its checks (analysis/) and the sound simulation all read the curve from here,
so a change of the driver's numbers is one edit in this file.

    height(r) = z_s + D * (1 - (1 - u)^p * e^(-k u)),   u = (r - r_s) / L,   flat beyond u = 1

height is measured towards the listener from the driver's front plane (the front of its flange), in mm; r is the
distance from the driver's axis. p and k are the project's own since its first build (p 1.45, k 0.25).

Decisions of 2026-12-17:
  - the curve starts on the cone's own line and at the cone's slope, at the top edge of the driver's frame (r_s);
    so the start height z_s and the start slope s_c come from the cone, not from habit;
  - it lands flat at the petal tips (r 240): L = 240 - r_s. The start slope of the formula is D (p + k) / L, so
    D = s_c L / (p + k);
  - from r_s to the seam (r 95) the curve is a separate ring over the driver's frame, which hides its 8 screws;
    beyond the seam it is the head's own surface. The seat, and with it the driver, does not move.

Photo values until the flange is measured: the cone's edge (55, -5) and its slope 0.38 were read off a photograph
(the same driver description as analysis/waveguide_bem.py); r_s 75 is the frame's top edge.

Prior art checked: Geddes' rule for waveguides (start at the driver's exit angle; a break in slope diffracts);
no published 'exponential spiral' profile exists, the formula is this project's own.
"""
import math

import numpy as np

# the driver, mm
DRIVER_FRONT_Y = -187.0 + 60.0 * (1 + 5.5 / 130) ** 1.45 * math.exp(0.25 * 5.5 / 130)   # Y of the flange's front: unchanged since 2026-12-07
CONE_EDGE = (55.0, -5.0)          # (r, height) of the cone's outer edge, from the photograph
CONE_SLOPE = 0.38                 # the cone's slope there (20.8 degrees)
SCREW = dict(d=7.6, h=2.2)        # M4 button head, ISO 7380
HOLE_PCR = 164.2 / 2              # the 8 screws' circle (SICA's drawing)
# the curve
R_S = 75.0                        # start: the frame's top edge
R_LAND = 240.0                    # lands flat here: the petal tips
P, K = 1.45, 0.25
# the ring
R_SEAM = 95.0                     # ring | head
LEDGE_R0 = 88.0                   # the head's ledge under the ring runs from here (the recess edge) to R_SEAM
POCKET = dict(d=7.9, depth=2.5)   # over each screw head, in the ring's back
COVER_MIN = 1.2                   # least plastic over a pocket, square to the surface
BACK_CHAMFER = 0.4                # 45-degree chamfer on every edge of the ring's back: the first layers spread on the bed
LIP_WALL_MIN = 0.9                # least plastic between a pocket and the inner lip: two printed lines


def z_start():
    """the cone's line at R_S"""
    return CONE_EDGE[1] + CONE_SLOPE * (R_S - CONE_EDGE[0])


def fit():
    """the curve's constants for the present numbers: L, D and the start height z_s"""
    L = R_LAND - R_S
    return dict(L=L, D=CONE_SLOPE * L / (P + K), z_s=z_start())


def _out(r, v):
    return float(v) if np.ndim(r) == 0 else v


def height(r):
    """towards the listener from the driver's front plane, mm. Flat at z_s inside R_S and beyond R_LAND."""
    f = fit()
    u = np.clip((np.asarray(r, float) - R_S) / f['L'], 0.0, 1.0)
    return _out(r, f['z_s'] + f['D'] * (1 - (1 - u) ** P * np.exp(-K * u)))


def slope(r):
    """d height / d r; 0 outside R_S .. R_LAND"""
    f = fit()
    u = np.asarray((np.asarray(r, float) - R_S) / f['L'])
    inside = (u > 0) & (u < 1)
    w = np.where(inside, 1 - u, 1.0)
    d = f['D'] / f['L'] * np.exp(-K * u) * (P * w ** (P - 1) + K * w ** P)
    return _out(r, np.where(inside, d, 0.0))


def surface_y(r):
    """Y of the acoustic surface (the front is -Y)"""
    return _out(r, DRIVER_FRONT_Y - np.asarray(height(r)))


def pocket_cover(r_pcr=None):
    """least plastic over a screw pocket, square to the surface: the pocket's disc (POCKET d) sampled about every
    0.25 mm, at each point (height - pocket depth) * cos(atan(slope))"""
    r_pcr = HOLE_PCR if r_pcr is None else r_pcr
    rad = POCKET['d'] / 2
    n = int(math.ceil(rad / 0.25))
    pts = [(0.0, 0.0)]
    for i in range(1, n + 1):
        a = rad * i / n
        m = int(math.ceil(2 * math.pi * a / 0.25))
        t = np.arange(m) * 2 * math.pi / m
        pts += list(zip(a * np.cos(t), a * np.sin(t)))
    x, y = np.array(pts).T
    r = np.hypot(r_pcr + x, y)
    return float(((height(r) - POCKET['depth']) * np.cos(np.arctan(slope(r)))).min())


def lip_wall():
    """least plastic between a screw pocket and the ring's inner lip: at the back face, where both are chamfered"""
    return HOLE_PCR - POCKET['d'] / 2 - R_S - 2 * BACK_CHAMFER
