"""check_os_lem.py - a second opinion on the line model: the same 74 measured sections, without filling, run through os-lem,
an independent open-source program of the same kind (https://github.com/vladimir42000/os-lem, GPL-3).

Run after tl_v2_acoustic.py:
  git clone https://github.com/vladimir42000/os-lem
  pip install numpy scipy PyYAML
  python analysis/check_os_lem.py path/to/os-lem/src        (writes analysis/acoustic_tl_v2/os_lem_check.json)

Compares the peaks and dips of the woofer's impedance: they carry the line's length, its areas and its tuning.
os-lem cannot compute the filling, so this says nothing about the filled line.

Prior art checked: Hornresp is the usual reference; it is a closed Windows program without command line or programming interface.
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, os.path.join(HERE, 'analysis'))
from os_lem.api import run_simulation
from tl_model import DRV
OUT = os.path.join(HERE, 'analysis', 'acoustic_tl_v2')
A = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))['audit']
s = np.array([x['s'] for x in A['stations']]) / 1000; area = np.array([x['measured_cm2'] for x in A['stations']]) * 1e-4
cuts = sorted({0.0, A['line_length_mm'] / 1000, 0.039, 0.073, *((s[1:] + s[:-1]) / 2)})             # 39-73 mm: the driver's magnet stands in the line
els, node = [dict(id='cone', type='radiator', node='front', model='infinite_baffle_piston', area=DRV['Sd'])], 'rear'
for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
    mid = (a + b) / 2; S = float(area[np.abs(s - mid).argmin()]) - (math.pi * 0.051 ** 2 if 0.039 < mid < 0.073 else 0.0)
    nxt = 'mouth' if n == len(cuts) - 2 else 'n%d' % n
    els.append(dict(id='d%d' % n, type='waveguide_1d', node_a=node, node_b=nxt, length=b - a, area_start=S, area_end=S, profile='conical', segments=1)); node = nxt
els.append(dict(id='out', type='radiator', node='mouth', model='flanged_piston', area=S))
model = dict(meta=dict(name='tl_v2, empty'), elements=els, observations=[dict(id='z', type='input_impedance', target='drv')],
             driver=dict(id='drv', model='em_explicit', node_front='front', node_rear='rear', **{k: DRV[k] for k in ('Re', 'Le', 'Bl', 'Mms', 'Cms', 'Rms', 'Sd')}))
f = np.geomspace(15, 420, 900); z = np.abs(run_simulation(model, f).series['z'])
turn = lambda v: [round(float(f[i]), 1) for i in range(1, len(f) - 1) if v[i] > v[i - 1] and v[i] > v[i + 1]]
mine = json.load(open(os.path.join(OUT, 'acoustic_summary.json')))['empty_line_plain_inductance_hz']
res = dict(what='empty line: frequencies of the impedance peaks and dips, Hz', sections=len(cuts) - 1,
           peaks=dict(os_lem=turn(z), this_repo=mine['peaks'][:len(turn(z))]), dips=dict(os_lem=turn(-z), this_repo=mine['dips'][:len(turn(-z))]))
res['largest_difference_percent'] = round(max(abs(a / b - 1) * 100 for k in ('peaks', 'dips') for a, b in zip(res[k]['os_lem'], res[k]['this_repo'])), 1)
json.dump(res, open(os.path.join(OUT, 'os_lem_check.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
