"""check_hornresp.py - the line model against Hornresp (http://www.hornresp.net/), the usual free program for horns and transmission lines.

  python analysis/check_hornresp.py          (after tl_v2_acoustic.py; writes analysis/hornresp/hornresp_check.json and the chart)

Hornresp has no command line, so its part was done in its window (version 60.00) and is stored in analysis/hornresp/:
  record_*.txt   the speaker as Hornresp records: empty, half, planned and double filling. Load with File > Import > Hornresp Record.
  result_*.txt   what Hornresp exported: sound level (spl), ohms (ze), cone travel (xd).
A record holds four tapered pieces, not 74 sections. Their areas (120, 859, 220, 249, 179 cm2) and the first length were fitted once, so that
the model here gives nearly the same filled curves for the four pieces as for the 74 sections (within 0.6 dB, 25-300 Hz). The other lengths are
the filling's borders. Only for the empty pipe do the four pieces miss the narrow spikes above 150 Hz.
Independent here: everything, the filling's formula too. Hornresp takes the same flow resistance and works out the rest its own way.

Prior art checked: pywinauto and similar could drive the window; not used, the exported files are enough to repeat the comparison.
"""
import json, os
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'hornresp')
C = json.load(open(os.path.join(HERE, 'acoustic_tl_v2', 'line_curves.json'), encoding='utf-8')); f = np.array(C['freq_hz']); MINE = C['mouth_at_the_cone']
drive = 10 ** (np.array(C['program_1_db']) / 20) * C['full_power_v'] / 2.83                          # program 1 at the amplifier's full power

def table(name):
    return np.array([[float(v) for v in l.split('\t') if v.strip()] for l in open(os.path.join(D, name), encoding='cp1252') if l[:1].isdigit()])
def hornresp(case):
    """level, ohms and cone travel (rms, as here; Hornresp gives the peak) at the model's frequencies"""
    if case == 'empty': t = table('result_empty.txt'); cols = [(t[:, 0], t[:, k]) for k in (4, 5, 6)]
    else: cols = [(t[:, 0], t[:, 1]) for t in (table('result_%s_%s.txt' % (case, k)) for k in ('spl', 'ze', 'xd'))]
    lev, ohm, trav = [np.interp(np.log10(f), np.log10(a), b) for a, b in cols]; return lev, ohm, trav / np.sqrt(2)

res = dict(what='Hornresp 60.00 against this repository, 30-250 Hz (empty pipe: 30-120 Hz, below its narrow spikes), plain 0.44 mH coil; travel: program 1 at the amplifier\'s full %.1f V' % C['full_power_v'], cases={})
for case in ('empty', 'half', 'filled', 'double'):
    lev, ohm, trav = hornresp(case); res['cases'][case] = {}
    for model in (('rigid',) if case == 'empty' else ('rigid', 'miki')):
        r = {k: np.array(v) for k, v in MINE[case + '_' + model].items()}; d = lev - r['level_db']; m = (f >= 30) & (f <= (120 if case == 'empty' else 250)); i = int(np.abs(d[m]).argmax())
        res['cases'][case]['no filling' if case == 'empty' else model] = dict(
            level_rms_difference_db=round(float(np.sqrt(np.mean(d[m] ** 2))), 2), level_largest_difference_db=round(float(d[m][i]), 2), at_hz=round(float(f[m][i])),
            largest_travel_mm=dict(hornresp=round(float((trav * drive).max()), 2), this_repo=round(float((r['travel_mm'] * drive).max()), 2)),
            least_ohms_35_60_hz_at=dict(hornresp=round(float(f[(f > 35) & (f < 60)][ohm[(f > 35) & (f < 60)].argmin()]), 1), this_repo=round(float(f[(f > 35) & (f < 60)][r['impedance_ohm'][(f > 35) & (f < 60)].argmin()]), 1)))
json.dump(res, open(os.path.join(D, 'hornresp_check.json'), 'w'), indent=1); print(json.dumps(res, indent=1))

# ---------- chart: same looks as in tl_v2_acoustic.py (blue solid = as planned, orange dotted = filling worked out a second way, grey dashed = comparison)
C1, C2, GREY, INK, INK2 = '#257de0', '#f47230', '#9c9c9c', '#191919', '#666666'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#cccccc', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#eeeeee', 'grid.linewidth': 0.8})
fig, axs = plt.subplots(2, 1, figsize=(9, 8.2)); lev, ohm, _ = hornresp('filled'); e_lev, e_ohm, _ = hornresp('empty')
for ax, y, e, key, ttl, lab in ((axs[0], lev, e_lev, 'level_db', 'Sound level, no filters, 2.83 V at 1 m', 'sound level (dB)'),
                                (axs[1], ohm, e_ohm, 'impedance_ohm', 'Woofer impedance', 'woofer impedance |Z| (Ω)')):
    ax.plot(f, e, color=GREY, lw=1.6, ls=(0, (4, 2)), label='Hornresp, pipe empty')
    ax.plot(f, y, color=INK, lw=5, alpha=0.25, solid_capstyle='round', label='Hornresp, filling as planned')
    ax.plot(f, MINE['filled_rigid'][key], color=C1, lw=2, label='this project, filling as planned')
    ax.plot(f, MINE['filled_miki'][key], color=C2, lw=2, ls=(0, (1, 1.5)), label='this project, filling worked out a second way')
    ax.set_xscale('log'); ax.set_xlim(25, 300); t = (30, 40, 50, 60, 80, 100, 150, 200, 300); ax.set_xticks(t); ax.set_xticklabels([str(v) for v in t]); ax.minorticks_off()
    ax.set_ylabel(lab); ax.set_title(ttl, loc='left', fontsize=11, color=INK)
axs[0].set_ylim(70, 108); axs[1].set_ylim(0, 85); axs[1].set_xlabel('frequency (Hz)'); axs[0].legend(loc='upper left', frameon=False, fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(D, 'hornresp_chart.png'), dpi=110)
