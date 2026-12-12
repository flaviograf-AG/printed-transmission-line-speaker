"""check_os_lem.py - a second opinion on the line model: the same 74 measured sections run through os-lem,
an independent open-source program of the same kind (https://github.com/vladimir42000/os-lem, GPL-3).

Run after tl_v2_acoustic.py:
  git clone https://github.com/vladimir42000/os-lem
  pip install numpy scipy PyYAML
  python analysis/check_os_lem.py path/to/os-lem/src        (writes analysis/acoustic_tl_v2/os_lem_check.json)

1. Empty line, os-lem exactly as it is: peaks and dips of the woofer's impedance. They carry the line's length, areas and tuning.
2. Filled line: sound level and cone travel. os-lem knows only a fixed loss per metre, not a fibre filling. So its solver gets the two published
   fibre formulas (rigid frame; Miki 1990) section by section, in memory only. Independent here: the solver, the driver, the radiation at cone
   and mouth. Not independent: the fibre formulas and the planned flow resistivity. Those only a measurement can check.

Prior art checked: Hornresp, the usual reference, has no command line; its comparison is in check_hornresp.py, from files it exported.
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, os.path.join(HERE, 'analysis'))
import os_lem.solve
from os_lem.api import run_simulation
from os_lem.constants import C0, RHO0
from tl_model import DRV
OUT = os.path.join(HERE, 'analysis', 'acoustic_tl_v2'); load = lambda *p: json.load(open(os.path.join(HERE, *p), encoding='utf-8'))
A = load('tl_v2_report.json')['audit']; FILL = load('analysis', 'padding', 'fill.json')['zones']
s = np.array([x['s'] for x in A['stations']]) / 1000; area = np.array([x['measured_cm2'] for x in A['stations']]) * 1e-4
DELTA = 0.09                                                                                        # extra path from the mouth, as in tl_v2_acoustic.py

def run(f, filled):
    """os-lem on the line; a section's 'loss' carries its flow resistivity when filled."""
    cuts = sorted({0.0, A['line_length_mm'] / 1000, 0.039, 0.073, *((s[1:] + s[:-1]) / 2),              # 39-73 mm: the driver's magnet stands in the line
                   *((z[k] for z in FILL for k in ('s_from_m', 's_to_m')) if filled else ())})
    els, node = [dict(id='cone', type='radiator', node='front', model='infinite_baffle_piston', area=DRV['Sd'])], 'rear'
    for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
        mid = (a + b) / 2; S = float(area[np.abs(s - mid).argmin()]) - (math.pi * 0.051 ** 2 if 0.039 < mid < 0.073 else 0.0)
        nxt = 'mouth' if n == len(cuts) - 2 else 'n%d' % n
        sig = next((float(z['pa_s_m2']) for z in FILL if z['s_from_m'] < mid <= z['s_to_m']), 0.0) if filled else 0.0
        els.append(dict(id='d%d' % n, type='waveguide_1d', node_a=node, node_b=nxt, length=b - a, area_start=S, area_end=S, profile='conical', segments=1, loss=sig)); node = nxt
    els.append(dict(id='out', type='radiator', node='mouth', model='flanged_piston', area=S))
    obs = [dict(id='z', type='input_impedance', target='drv'), dict(id='x', type='cone_displacement', target='drv'),
           dict(id='qc', type='element_volume_velocity', target='cone'), dict(id='qm', type='element_volume_velocity', target='out')]
    r = run_simulation(dict(meta=dict(name='tl_v2'), elements=els, observations=obs,
                            driver=dict(id='drv', model='em_explicit', node_front='front', node_rear='rear', **{k: DRV[k] for k in ('Re', 'Le', 'Bl', 'Mms', 'Cms', 'Rms', 'Sd')})), f).series
    w = 2 * np.pi * f; p = 1j * w * RHO0 / (2 * np.pi) * (r['qc'] + r['qm'] * np.exp(-1j * w / C0 * DELTA) / (1 + DELTA))
    return len(cuts) - 1, np.abs(r['z']), np.abs(r['x']) * 1e3, 20 * np.log10(np.abs(p) / 2e-5)

def fibre(model):
    """os-lem's section, with the fibre's density and speed of sound instead of a plain loss."""
    def admittance(omega, length, S, loss_np_per_m=0.0):
        sig = loss_np_per_m; zr = g = 1.0
        if sig > 0 and model == 'rigid': zr = g = np.sqrt(1 - 1j * sig / (omega * RHO0))
        elif sig > 0: X = omega / (2 * np.pi) / sig; zr = 1 + 0.070 * X ** -0.632 - 0.107j * X ** -0.632; g = 1 + 0.109 * X ** -0.618 - 0.160j * X ** -0.618
        gl = 1j * omega / C0 * g * length; sh = np.sinh(gl)
        return np.array([[np.cosh(gl), -1], [-1, np.cosh(gl)]]) / sh / (RHO0 * C0 / S * zr)
    return admittance

# 1 the empty line
f = np.geomspace(15, 420, 900); n, z, _, _ = run(f, False)
turn = lambda v: [round(float(f[i]), 1) for i in range(1, len(f) - 1) if v[i] > v[i - 1] and v[i] > v[i + 1]]
mine = load('analysis', 'acoustic_tl_v2', 'acoustic_summary.json')['empty_line_plain_inductance_hz']
res = dict(what='empty line: frequencies of the impedance peaks and dips, Hz', sections=n,
           peaks=dict(os_lem=turn(z), this_repo=mine['peaks'][:len(turn(z))]), dips=dict(os_lem=turn(-z), this_repo=mine['dips'][:len(turn(-z))]))
res['largest_difference_percent'] = round(max(abs(a / b - 1) * 100 for k in ('peaks', 'dips') for a, b in zip(res[k]['os_lem'], res[k]['this_repo'])), 1)
# 2 the filled line
C = load('analysis', 'acoustic_tl_v2', 'line_curves.json'); f = np.array(C['freq_hz']); m = (f >= 30) & (f <= 250)
drive = 10 ** (np.array(C['program_1_db']) / 20) * C['full_power_v'] / 2.83                          # program 1 at the amplifier's full power
res['filled_line'] = dict(what='os-lem\'s solver with the fibre formulas against this repository, 30-250 Hz; cone travel with program 1 at the amplifier\'s full %.1f V' % C['full_power_v'])
plain = os_lem.solve.uniform_segment_admittance
for model in ('rigid', 'miki'):
    os_lem.solve.uniform_segment_admittance = fibre(model); _, z, x, lev = run(f, True); os_lem.solve.uniform_segment_admittance = plain
    d = lev - np.array(C[model]['level_db']); xo, xm = x * drive, np.array(C[model]['travel_mm']) * drive
    res['filled_line'][model] = dict(level_largest_difference_db=round(float(np.abs(d[m]).max()), 2), level_rms_difference_db=round(float(np.sqrt(np.mean(d[m] ** 2))), 2),
                                     largest_travel_mm=dict(os_lem=round(float(xo.max()), 2), this_repo=round(float(xm.max()), 2)), at_hz=dict(os_lem=round(float(f[xo.argmax()])), this_repo=round(float(f[xm.argmax()]))))
json.dump(res, open(os.path.join(OUT, 'os_lem_check.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
