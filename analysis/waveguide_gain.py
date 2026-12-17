"""waveguide_gain.py - what the printed head adds to SICA's published curves, for woofer and tweeter, at 0-60 degrees.

Run after waveguide_bem.py and sica_polar.py (their results are included):  python analysis/waveguide_gain.py [head]
head: a case of waveguide_bem.json, es240 (the printed head since 2026-12-17) unless given; petals is the head of 2026-12-13.
Writes analysis/waveguide/gain.json, which tl_v2_acoustic.py reads, and the chart waveguide/w1_rim_and_beam.png.

A cone that moves as one piece, or a bare dome, sends more sound sideways above 2 kHz than SICA measured on the real driver, and it is this
sideways sound that reaches the edge. Nobody has measured how the single rings of this cone move. So the driver is described in eight ways, and
the result is their mean, with their range beside it: in each of two likely test boxes, once as one piece, and three times with the seven rings of
waveguide_bem.py weighted, in size and in time, until the sound in the box is about as narrow as SICA measured it (sica_polar.py), kept more or
less close to one piece. The same weights then drive the rings in the head. From 600 Hz (woofer) and 1.2 kHz (tweeter) up; below that the cone does
move as one piece. Above 4 kHz the edge gets hardly any sound, and only the driver's own narrowing is left.

Prior art checked: this is the equivalent-source method (near-field data replaced by a set of simple sources fitted to a measurement),
standard in acoustics; scipy's least squares does the fitting. Importing a measured source into ABEC / AKABAK would do the same.
"""
import json, os, sys
import numpy as np
from scipy.optimize import least_squares
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, 'analysis', 'waveguide')
B = json.load(open(os.path.join(OUT, 'waveguide_bem.json'))); POL = json.load(open(os.path.join(HERE, 'analysis', 'sica_z004102', 'polar.json')))
FQ, ANG, N = np.array(B['freq_hz']), np.array(B['angles_deg']), len(B['ring_radii_mm'])
P = {k: np.array(v['re']) + 1j * np.array(v['im']) for k, v in B['result'].items()}                    # [frequency][ring][angle]
BOXES = [k for k in P if k.startswith('box')]; HEAD, OLD = (sys.argv[1:] or ['es240'])[0], 'round edge'; PREV = 'petals'   # PREV: the head before the ES curve (until 2026-12-17)
HOLDS = ('one piece', 6.0, 12.0, 20.0); C = 343.0
DEPTH = np.array([27, 24, 17.5, 13.5, 10, 6.5, 2]) / 1000                                                  # m, middle of each ring behind the front
FIT = {'woofer': 600.0, 'tweeter': 1200.0}; SEEN = ANG <= 75; db = lambda z: 20 * np.log10(np.abs(z) + 1e-12)


def target(who, fq):
    f = np.array(sorted(map(float, POL['level_db'][who]))); v = np.array([POL['level_db'][who]['%g' % x] for x in f])
    return np.array([np.interp(np.log(fq), np.log(f), v[:, i]) for i in range(len(ANG))])


def start(who, fq, lag):
    """woofer: the whole cone, the movement running outwards and arriving later there (lag 1 = all rings in step at the front plane); tweeter: the dome"""
    if who == 'tweeter': return np.eye(N)[0].astype(complex)
    return np.exp(2j * np.pi * fq * lag * (DEPTH[1] - DEPTH) / C)


def weights(who, i, box, hold):
    """complex weights of the rings that give SICA's measured beam in this box; hold: how strongly they are kept near the starting guess"""
    fq = FQ[i]
    if fq < FIT[who]: return start(who, fq, 0.0), 0.0
    if hold == 'one piece': y = db(start(who, fq, 0.0) @ P[box][i]); return start(who, fq, 0.0), float(np.sqrt(np.mean((y - y[0] - target(who, fq))[SEEN] ** 2)))
    t = target(who, fq); p = P[box][i]; w_err = np.where(ANG <= 45, 1.0, 0.5)[SEEN]; best = None
    for lag in ((0.0, 0.5, 1.0) if who == 'woofer' else (0.0,)):
        w0 = start(who, fq, lag)
        def miss(x):
            w = x[:N] + 1j * x[N:]; y = db(w @ p); return np.concatenate(((y - y[0] - t)[SEEN] * w_err, hold * (x - np.concatenate((w0.real, w0.imag)))))
        s = least_squares(miss, np.concatenate((w0.real, w0.imag)))
        if best is None or s.cost < best.cost: best = s
    w = best.x[:N] + 1j * best.x[N:]; y = db(w @ p)
    return w, float(np.sqrt(np.mean((y - y[0] - t)[SEEN] ** 2)))


res, old, prev, hi = {}, {}, {}, [5000.0, 6300.0, 8000.0, 10000.0, 12500.0, 16000.0, 19000.0]
for who in ('woofer', 'tweeter'):
    errs, runs = [], {h: [] for h in (HEAD, OLD, PREV)}
    for box in BOXES:
        for hold in HOLDS:
            W = [weights(who, i, box, hold) for i in range(len(FQ))]; errs.append([e for _, e in W])
            for h in runs:
                g = np.array([np.log((w @ P[h][i]) / (w @ P[box][i])[0]) for i, (w, _) in enumerate(W)])
                g.imag = np.unwrap(g.imag, axis=0); g.imag -= 2 * np.pi * np.round(g.imag[0] / 2 / np.pi); runs[h].append(g)
    runs = {h: np.array(r) for h, r in runs.items()}; g = runs[HEAD].mean(0); lev = {h: r.real * 20 / np.log(10) for h, r in runs.items()}
    # the low end: below 150 Hz nothing changes against a box of this size. Above 4 kHz: no edge, only the driver's own beam
    own = np.array([target(who, min(x, 5000.0 if who == 'woofer' else x)) for x in hi])
    res[who] = dict(freq_hz=FQ.tolist() + hi, gain_db={int(a): np.round(np.concatenate((lev[HEAD].mean(0)[:, j], own[:, j])), 2).tolist() for j, a in enumerate(ANG) if a <= 60},
                    later_deg={int(a): np.round(np.concatenate((np.degrees(g.imag[:, j]), np.zeros(len(hi)))), 1).tolist() for j, a in enumerate(ANG) if a <= 60},
                    box_level_db=np.round(np.mean([[db((start('woofer', f, 0.0) @ P[b][i])[0]) for i, f in enumerate(FQ)] for b in BOXES], axis=0), 2).tolist(),
                    beam_fit_rms_db=np.round(np.mean([e for k, e in enumerate(errs) if k % len(HOLDS)], 0), 2).tolist(), beam_off_rms_db_one_piece=np.round(np.mean(errs[::len(HOLDS)], 0), 2).tolist(), spread_db={int(a): np.round(np.ptp(lev[HEAD][:, :, j], axis=0), 1).tolist() for j, a in enumerate(ANG) if a in (0, 10, 15, 20, 30)},
                    with_round_edge_db={int(a): np.round(lev[OLD].mean(0)[:, j], 2).tolist() for j, a in enumerate(ANG) if a <= 60},
                    with_round_edge_spread_db={int(a): np.round(np.ptp(lev[OLD][:, :, j], axis=0), 1).tolist() for j, a in enumerate(ANG) if a in (0, 20)},
                    with_earlier_curve_db={int(a): np.round(lev[PREV].mean(0)[:, j], 2).tolist() for j, a in enumerate(ANG) if a <= 60})
    old[who], prev[who] = lev[OLD].mean(0), lev[PREV].mean(0)
    print('\n' + who, 'gain of the head over SICA\'s curve, dB'); print('   Hz          ', ' '.join('%5d' % f for f in FQ))
    for a in (0, 5, 10, 15, 20, 25, 30, 45, 60): print('   %2d deg       ' % a, ' '.join('%5.1f' % v for v in lev[HEAD].mean(0)[:, list(ANG).index(a)]))
    for a in (0, 15, 20, 30): print('   spread %2d    ' % a, ' '.join('%5.1f' % v for v in res[who]['spread_db'][a]))
    for a in (0, 10, 20): print('   round edge %2d' % a, ' '.join('%5.1f' % v for v in old[who][:, list(ANG).index(a)]))
    print('   beam fit rms ', ' '.join('%5.2f' % v for v in res[who]['beam_fit_rms_db'])); print('   one piece rms', ' '.join('%5.2f' % v for v in res[who]['beam_off_rms_db_one_piece']))
json.dump(dict(note='gain_db[angle]: level in front of the printed head at this angle minus SICA\'s curve (on axis, in its box); later_deg: phase, positive = later. Mean of eight descriptions of the driver; spread_db: their range. with_round_edge_db: the same head with the round edge it had before the petals',
               head=HEAD, **res), open(os.path.join(OUT, 'gain.json'), 'w'), indent=1)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
for a, who in zip(ax, ('woofer', 'tweeter')):
    v = {k: np.array(x[:len(FQ)]) for k, x in res[who]['gain_db'].items()}; m = FQ >= (250 if who == 'woofer' else 1500)
    a.plot(FQ[m], old[who][m, 0], color='#9c9c9c', lw=1.6, ls=(0, (4, 2)), label='exactly from the front, with the round edge of an earlier version')
    if HEAD != PREV:
        a.plot(FQ[m], prev[who][m, 0], color='#444444', lw=1.6, ls=(0, (1, 1.6)), label='exactly from the front, with the earlier curve (until 2026-12-17)')
    for k, c, w in ((0, '#f2a600', 1.8), (15, '#257de0', 2.4), (30, '#00b894', 1.8)): a.plot(FQ[m], v[k][m], color=c, lw=w, label='%s' % ('exactly from the front' if k == 0 else '%d° beside the axis%s' % (k, ': your seat' if k == 15 else '')))
    a.set_xscale('log'); t = [x for x in (300, 500, 700, 1000, 1500, 2000, 2500, 3000, 4000) if x >= FQ[m][0]]; a.set_xticks(t); a.set_xticklabels([str(x) if x < 1000 else '%gk' % (x / 1000) for x in t]); a.minorticks_off()
    a.axhline(0, color='#bbbbbb', lw=1); a.grid(color='#eeeeee'); a.set_ylim(-18, 8); a.set_title('8  ' + who.capitalize() + ': what the waveguide adds and takes away', loc='left', fontsize=11); a.set_xlabel('frequency (Hz)')
    for s in ('top', 'right'): a.spines[s].set_visible(False)
ax[0].set_ylabel('change against SICA\'s plain test box (dB)'); fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.legend(*ax[0].get_legend_handles_labels(), loc='lower center', ncol=3, frameon=False, fontsize=10); fig.savefig(os.path.join(OUT, 'w1_rim_and_beam.png'), dpi=110)
