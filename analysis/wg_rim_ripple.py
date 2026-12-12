"""Rim ripple of the Ø416 waveguide: how much of it is left with a petal-shaped rim, or when heard off the axis.

Estimate only (2026-12-10). The rim is taken as a ring of equal small sources: each part of the rim sends a
delayed copy of the sound to the listener, and the ripple is as strong as those copies arrive together. A round rim
with the driver at its centre is the worst case on the axis (all copies together = 1.00). Not a simulation: no
change of strength along a notched rim, no sound through the gaps between petals.

Prior art checked: the principle is Olson's (driver centred on a round baffle = strongest ripple; varied edge
distances smear it). A 3D boundary-element run (AKABAK / ABEC, mesh from ATH) is the proper tool and was not run.

Run: python analysis/wg_rim_ripple.py
"""
import math
import numpy as np
from scipy.special import j0

C = 343.0
R_RIM, R_START = 205.0, 88.0                                     # mm: trimmed rim, edge of the driver recess
FREQS = (1100, 2200, 2700, 3500, 5000)

def depth(r):                                                    # documented profile, mm behind the mouth plane
    u = (r - 93.5) / 130.0
    return 60 * (1 - u) ** 1.45 * math.exp(-0.25 * u)

def extra_path(r_rim):
    """mm: path of the sound that leaves at a rim cut at r_rim, minus the direct path, far away on the axis."""
    rr = np.linspace(R_START, r_rim, 400); zz = np.array([depth(x) for x in rr])
    along = R_START + float(np.sum(np.hypot(np.diff(rr), np.diff(zz))))
    return along - (depth(R_START) - depth(r_rim))               # the rim is that much nearer the listener

def left_with_petals(r_min, shape, fq, n=5):
    phi = np.linspace(0, 2 * np.pi, 3600, endpoint=False); t = (n * phi / (2 * np.pi)) % 1
    frac = 0.5 + 0.5 * np.cos(2 * np.pi * t) if shape == 'smooth' else np.abs(2 * t - 1)
    d = np.array([extra_path(x) for x in np.round(r_min + (R_RIM - r_min) * frac, 1)]) / 1000.0
    return abs(np.mean(np.exp(-2j * np.pi * fq * d / C)))

def left_off_axis(deg, fq):                                      # round rim, listener deg off the axis
    return abs(j0(2 * np.pi * fq * R_RIM / 1000.0 * math.sin(math.radians(deg)) / C))

if __name__ == '__main__':
    print('extra path (mm):', {r: round(extra_path(r)) for r in (205, 170, 150, 130, 110)})
    print('share of the round rim\'s on-axis ripple that is left, at', FREQS, 'Hz')
    for shape in ('smooth', 'pointed'):
        for r_min in (170, 150, 130, 110):
            print('  five %s petals, notches to r = %d:' % (shape, r_min), ' '.join('%.2f' % left_with_petals(r_min, shape, q) for q in FREQS))
    for deg in (5, 10, 12, 15, 20):
        print('  round rim, %2d deg off the axis:    ' % deg, ' '.join('%.2f' % left_off_axis(deg, q) for q in FREQS))
    for dist in (2.5, 3.0):
        print('ear at 1.0 m, driver axis at 0.478 m, %.1f m away: %.1f deg above the axis' % (dist, math.degrees(math.atan((1.0 - 0.478) / dist))))
