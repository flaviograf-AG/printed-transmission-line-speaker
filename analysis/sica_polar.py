"""sica_polar.py - how narrow the sound of woofer and tweeter is, read from page 2 of SICA's data sheet Z004102.

Run with the data sheet, which is not included (link in docs/calculations.md):  python analysis/sica_polar.py path/to/Z004102.pdf
Writes analysis/sica_z004102/polar.json: level at 0-90 degrees against the axis, measured by SICA in its own box.

Page 2 holds five polar curves per driver as vector drawings with one point every 5 degrees; these are exact. Between them the colour
maps (steps of 3 dB) give the angle of each step; the maps are then shifted to meet the curves where both exist.

Prior art checked: sica_trace.py does the same for the curves of pages 1 and 3. Digitisers such as WebPlotDigitizer need a person
to click; the drawing's own coordinates do not. Needs pymupdf and numpy.
"""
import json, os, sys
import numpy as np, pymupdf
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = pymupdf.open(sys.argv[1])[1]
A = np.arange(0, 91, 5)
CENTRE = {'tweeter': (440.6, 284.3), 'woofer': (441.3, 591.1)}              # of the two round diagrams, in points
R_TOP, PT_PER_DB = 98.9, (98.9 - 30.05) / 30                                # radius of the +6 dB ring; rings every 6 dB
FREQ_OF = {'tweeter': dict(red=16000, black=8000, purple=4000, green=2000, blue=1000), 'woofer': dict(red=3200, black=1600, purple=800, green=400, blue=200)}
MAP = {'tweeter': (pymupdf.Rect(30, 200, 295, 345), 1000.0), 'woofer': (pymupdf.Rect(30, 505, 300, 650), 200.0)}     # region on the page, lowest frequency


def colour(c):
    r, g, b = c
    return 'black' if max(c) < 0.1 else 'red' if r > 0.8 else 'blue' if b > 0.8 else 'green' if g > 0.6 and r < 0.4 else 'purple'


curves = {'woofer': {}, 'tweeter': {}}
for d in PAGE.get_drawings():
    if len(d['items']) != 72: continue
    p = np.array([[i[1].x, i[1].y] for i in d['items']]); who = 'tweeter' if p[:, 1].mean() < 440 else 'woofer'
    x, y = p[:, 0] - CENTRE[who][0], CENTRE[who][1] - p[:, 1]
    level, ang = (np.hypot(x, y) - R_TOP) / PT_PER_DB + 6, np.degrees(np.arctan2(x, y)); o = np.argsort(ang); f = lambda a: np.interp(a, ang[o], level[o])
    curves[who][FREQ_OF[who][colour(d['color'])]] = (f(A) + f(-A)) / 2 - f(0)


def read_map(who):
    """function: frequency -> level at the angles A, from the colour map"""
    pix = PAGE.get_pixmap(dpi=400, clip=MAP[who][0]); im = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(int)
    vivid = (im.max(2) - im.min(2) > 60) | ((im[:, :, 0] > 100) & (im[:, :, 1] < 30)); cols = np.where(vivid.sum(0) > len(im) * 0.4)[0]; gap = np.where(np.diff(cols) > 15)[0][0]
    left, right, bar = cols[0], cols[gap], cols[-1] - 14; rows = np.where(vivid[:, left + 20:right - 20].mean(1) > 0.6)[0]; top, bottom = rows[0], rows[-1]
    steps = []                                                              # the legend's colours from the top: 0 to -3, -3 to -6, ...
    for y in range(top, bottom + 1):
        if steps and np.abs(steps[-1][0] - im[y, bar]).sum() <= 60: steps[-1][1] += 1
        else: steps.append([im[y, bar], 1])
    palette = np.array([c for c, n in steps if n > 8][:12])
    def at(fq):
        x = left + (right - left) * np.log(fq / MAP[who][1]) / np.log(20000 / MAP[who][1]); sides = []
        for sign in (1, -1):
            step = []
            for a in range(0, 100):
                px = im[int(round((top + bottom) / 2 - sign * a / 180 * (bottom - top) / 2)), int(round(x)) - 4:int(round(x)) + 5]
                d = np.abs(px[:, None] - palette[None]).sum(2); ok = d.min(1) < 50; step.append(np.median(d[ok].argmin(1)) if ok.any() else np.nan)
            edges = [(0, 0.0)]
            for k in range(1, 8):
                w = np.where(np.array(step) >= k)[0]
                if len(w): edges = [e for e in edges if e[0] < w[0] or e[0] == 0] + [(max(int(w[0]), 1), -3.0 * k)]
            ang, lev = np.array([e[0] for e in edges], float), np.array([e[1] for e in edges])
            v = np.interp(A, ang, lev); first = ang[1] if len(ang) > 1 else 90.0
            sides.append(np.where(A < first, lev[1] * (A / first) ** 2 if len(ang) > 1 else 0.0, v))       # round inside the first step
        return np.mean(sides, axis=0)
    return at


out = {}
FREQ = {'woofer': (200, 300, 400, 500, 600, 700, 800, 900, 1000, 1100, 1250, 1400, 1600, 1800, 1950, 2100, 2250, 2400, 2600, 2800, 3000, 3200, 3600, 4000, 5000),
        'tweeter': (1000, 1100, 1250, 1400, 1600, 1800, 2000, 2100, 2250, 2400, 2600, 2800, 3000, 3300, 3600, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 19000)}
for who in curves:
    m = read_map(who); known = sorted(curves[who]); known = [k for k in known if k >= MAP[who][1] * 1.02] or known
    off = np.array([curves[who][k] - m(k) for k in known]); print(who, 'curve minus map, largest up to 60 degrees:', np.round(np.abs(off[:, A <= 60]).max(1), 1).tolist(), 'dB at', known)
    out[who] = {}
    for fq in FREQ[who]:
        shift = np.array([np.interp(np.log(fq), np.log(known), off[:, i]) for i in range(len(A))])
        out[who][str(fq)] = np.round(curves[who][fq] if fq in curves[who] else np.minimum(m(fq * (1.02 if fq == MAP[who][1] else 1)) + shift, 0.5), 1).tolist()
json.dump(dict(source='SICA data sheet Z004102, page 2 (polar diagrams, dated 20/12/2018), measured by SICA in its own box', units='dB against the axis, mean of both sides',
               exact_hz={k: sorted(v) for k, v in curves.items()}, angles_deg=A.tolist(), level_db=out), open(os.path.join(HERE, 'analysis', 'sica_z004102', 'polar.json'), 'w'), indent=1)
for who in out:
    print(who, 'angle', A[::3].tolist())
    for k, v in out[who].items(): print('  %6s Hz' % k, v[::3])
