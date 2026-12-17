"""As-built acoustic estimate of the tl_v2 line and the first-test DSP settings (SICA 6.5 C 1.5 CP, Z004102), 1-D transfer-matrix model.

Reuses analysis/tl_model.py (driver data, same model class as Hornresp) and feeds it the line as built:
the 74 measured air cross-sections in tl_v2_report.json (audit stations), the driver magnet, the small resistance of
the wool in the cage (air passes at its sides; from bulb_airflow.py), light fill where the line has wool holders (rear cap and the start of run 3; zones from padding.py), the finned mouth.
Stuffing: rigid-frame flow-resistivity model (as before) and, as a cross-check, Miki (1990).
ESTIMATE: bends treated as straight; fill values are assumptions until measured.

Above 300 Hz the line model knows nothing of the driver, so the whole-range part uses SICA's own published curves
(analysis/sica_z004102/curves.json, read from the data sheet's vector plots by sica_trace.py): woofer and tweeter
without filter, both impedances, and SICA's passive crossover ZC04102 measured in SICA's box. What the waveguide and the
printed head change against such a box comes from waveguide_bem.py and waveguide_gain.py, for both drivers.
Placement: free-standing, at least 0.5 m from any wall, heard 10-20 degrees beside the axis (docs/placement.md).

Run: python analysis/tl_v2_acoustic.py   (writes analysis/acoustic_tl_v2/: acoustic_summary.json and charts a1-a7;
the README explains every line of every chart)
Prior art used: tl_model.py (textbook transfer matrix, the class of model Hornresp uses; Hornresp itself has no scripting),
Miki (1990) porous-material model, Pelegrinis, Horoshenkov & Burnett (2015) Kozeny-Carman flow resistivity of polyester fibre
(Garai & Pompoli 2005 rejected: that paper shows it does not fit), SICA ZC04102 passive crossover (preset 2 is its copy in DSP form, adapted to this speaker),
RBJ Audio-EQ-Cookbook biquads, Linkwitz-Riley crossover, minimum phase from a
published magnitude by the cepstrum method (what VituixCAD and REW do with traced curves; VituixCAD itself has no scripting).
Needs numpy, matplotlib and scipy (least-squares fits of the impedance model and of the DSP copy).
See docs/calculations.md."""
import json, os, sys
import numpy as np
REPO = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'analysis'))
from scipy.optimize import least_squares
from tl_model import rho, c, DRV            # SICA Z004102 Thiele-Small values, air
SICA = {k: (np.array(v[0]), np.array(v[1])) for k, v in json.load(open(os.path.join(REPO, 'analysis', 'sica_z004102', 'curves.json')))['curves'].items()}
# The voice coil: SICA gives one inductance, 0.44 mH, but its measured impedance (the traced ZMA) rises sooner and more gently, as iron
# losses make it do: 7.6 ohm at 1 kHz instead of 5.5. So Re + K (jw)^n is fitted to the measured curve; the rest of the driver is SICA's data.
def _coil():
    q, z = SICA['woofer_z']; m = (q > 150) & (q < 6000); s = 2j * np.pi * q[m]; motion = DRV['Bl'] ** 2 / (s * DRV['Mms'] + DRV['Rms'] + 1 / (s * DRV['Cms']))
    return least_squares(lambda p: np.log(np.abs(DRV['Re'] + p[0] * (s / 6283) ** p[1] + motion) / z[m]), [3.0, 0.6]).x
COIL_K, COIL_N = _coil()
def coil(w): return DRV['Re'] + COIL_K * (1j * w / 6283) ** COIL_N
REP = json.load(open(os.path.join(REPO, 'tl_v2_report.json')))
ST = REP['audit']['stations']
L_LINE = REP['audit']['line_length_mm'] / 1000.0
f = np.logspace(np.log10(10), np.log10(3000), 1200)
w = 2 * np.pi * f
V_AMP = 15.5                                 # V rms: about 30 W into 8 ohm, the most the TPA3116D2 gives cleanly at a 24 V supply
V_MAX = 11.0                                 # V rms at full volume: the fixed level in the board's program holds both channels 3 dB below that, about 15 W. No limiter
XMAX = 4.5e-3                                # SICA's Xmax, +/-4.5 mm: how far each way, so a peak value. simulate() gives the travel as a peak as well
                                             # (until 2026-12-15 it gave the rms travel, 1.41 times less, and full power seemed to stay inside Xmax).
MAG = (0.039, 0.073, np.pi * 0.051 ** 2)      # magnet Ø102 x 34 mm, 45.5-79.5 mm behind the driver's front = s 39-73 mm
S_DENSE = 0.08                               # where the cage's wool acts: just behind the driver
FLOW = json.load(open(os.path.join(REPO, 'analysis', 'padding', 'airflow.json')))
R_CAGE = float(next(v for k, v in FLOW['added_impedance'].items() if k.startswith('chosen'))['50 Hz'][0])
# light fill, only where the line has wool holders: (from s, to s, flow resistivity in Pa s/m2). Denser in the first third of the
# rear cap, from its joint face to the dome's first pair of hooks (55 degrees round the bend), lighter from there to run 3's net.
FILL = json.load(open(os.path.join(REPO, 'analysis', 'padding', 'fill.json')))['zones']
DELTA_MOUTH = 0.09                           # extra path from the mouth (floor) to a listener on the driver axis at 1 m

s_st = np.array([x['s'] for x in ST]) / 1000.0
a_st = np.array([x['measured_cm2'] for x in ST]) * 1e-4
edges = np.concatenate(([0.0], (s_st[1:] + s_st[:-1]) / 2, [L_LINE]))

def pieces(dl=0.005):
    """(s_mid, length, area) pieces of at most dl, the magnet's area taken out."""
    out = []
    for i in range(len(s_st)):
        a, b = edges[i], edges[i + 1]
        n = max(1, int(np.ceil((b - a) / dl)))
        for k in range(n):
            s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            sm = (s0 + s1) / 2
            S = a_st[i] - (MAG[2] if MAG[0] <= sm <= MAG[1] else 0.0)
            out.append((sm, s1 - s0, S))
    return out
PIECES = pieces()

def seg_matrix(S, l, sigma, model):
    if sigma <= 0:
        g = np.ones_like(w, dtype=complex); zr = g
    elif model == 'rigid':                   # effective density rho(1 - j sigma/(w rho)), adiabatic bulk modulus
        g = np.sqrt(1 - 1j * sigma / (w * rho)); zr = g
    else:                                    # Miki 1990, X = f/sigma
        X = f / sigma
        zr = 1 + 0.070 * X ** -0.632 - 1j * 0.107 * X ** -0.632
        g = 1 + 0.109 * X ** -0.618 - 1j * 0.160 * X ** -0.618
    k = w / c * g; Zc = rho * c / S * zr
    return np.cos(k * l), 1j * Zc * np.sin(k * l), 1j * np.sin(k * l) / Zc, np.cos(k * l)

def fill_at(s, part=1.0):
    return next((part * z['pa_s_m2'] for z in FILL if z['s_from_m'] < s <= z['s_to_m']), 0.0)

def simulate(R_dense=R_CAGE, fill=1.0, model='rigid', filt=1.0, V=2.83, fill_map=None, Ze=None, path=DELTA_MOUTH):
    """fill: share of the planned flow resistivity (1 = as planned); fill_map: optional function s -> sigma instead.
    V in volts rms, levels from rms pressure, as usual. The cone's travel x (m, each way) and the air speed in the mouth are peak values, as in SICA's Xmax and in Hornresp."""
    A = np.ones_like(w, dtype=complex); B = np.zeros_like(A); C = np.zeros_like(A); D = np.ones_like(A)
    dense_done = False
    for sm, l, S in PIECES:
        if not dense_done and sm > S_DENSE:
            A, B, C, D = A, A * R_dense + B, C, C * R_dense + D       # series resistance [[1, R], [0, 1]]
            dense_done = True
        sig = fill_map(sm) if fill_map else fill_at(sm, fill)
        a, b, cc, d = seg_matrix(S, l, sig, model)
        A, B, C, D = A * a + B * cc, A * b + B * d, C * a + D * cc, C * b + D * d
    S_end = PIECES[-1][2]
    ka = w / c * np.sqrt(S_end / np.pi)
    Zr = rho * c / S_end * (ka ** 2 / 2 + 1j * 0.85 * ka)            # flanged piston
    Zin = (A * Zr + B) / (C * Zr + D); H = 1 / (C * Zr + D)            # U_mouth / U_cone_back
    Ze = coil(w) if Ze is None else Ze
    Zm = DRV['Rms'] + 1j * w * DRV['Mms'] + 1 / (1j * w * DRV['Cms']) + DRV['Sd'] ** 2 * Zin
    u = filt * DRV['Bl'] * V / Ze / (Zm + DRV['Bl'] ** 2 / Ze)
    Ud = DRV['Sd'] * u
    pref = 1j * w * rho / (2 * np.pi)                                  # half space, 1 m
    p_cone = pref * Ud
    p_mouth = -pref * Ud * H * np.exp(-1j * w / c * path) / (1 + path)            # path: extra way from the mouth
    dB = lambda p: 20 * np.log10(np.abs(p) / 20e-6 + 1e-30)
    Zel = Ze + DRV['Bl'] ** 2 / Zm
    v_mouth = np.sqrt(2) * np.abs(Ud * H) / S_end
    return dict(spl=dB(p_cone + p_mouth), cone=dB(p_cone), mouth=dB(p_mouth), Z=Zel, x=np.sqrt(2) * np.abs(u / (1j * w)),
                v_mouth=v_mouth, H=H, ph_rel=np.degrees(np.angle(p_mouth / p_cone)))

# ---------- filters (analog prototypes; the ADAU1701 runs them as biquads at 48 kHz, no difference below 3 kHz)
def s_(fc): return 1j * f / fc
def hp2(fc, Q=0.7071): s = s_(fc); return s * s / (s * s + s / Q + 1)
def lp2(fc, Q=0.7071): s = s_(fc); return 1 / (s * s + s / Q + 1)
def low_shelf(f0, gain_db, Q=0.7071):        # RBJ cookbook shelf (SigmaStudio's shelving filter has the same form)
    Aa = 10 ** (gain_db / 40); s = s_(f0)
    return Aa * (s * s + np.sqrt(Aa) / Q * s + Aa) / (Aa * s * s + np.sqrt(Aa) / Q * s + 1)
def high_shelf(f0, gain_db, Q=0.7071):
    Aa = 10 ** (gain_db / 40); s = s_(f0)
    return Aa * (Aa * s * s + np.sqrt(Aa) / Q * s + 1) / (s * s + np.sqrt(Aa) / Q * s + Aa)
def peq(f0, gain_db, Q):
    Aa = 10 ** (gain_db / 40); s = s_(f0)
    return (s * s + s * Aa / Q + 1) / (s * s + s / (Aa * Q) + 1)
def band(y, lo, hi): m = (f >= lo) & (f <= hi); return y[m]
def at(y, fq): return float(np.interp(fq, f, y))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'analysis', 'acoustic_tl_v2')
os.makedirs(OUT, exist_ok=True)
FS = 48000.0
# The front, from waveguide_gain.py: what the printed head (petals, bent edge, bulb) adds to SICA's curves, which were measured in a plain box,
# for woofer and tweeter with the beam SICA measured. The seat is 10-20 degrees beside the axis (docs/placement.md).
WG = json.load(open(os.path.join(REPO, 'analysis', 'waveguide', 'gain.json')))
LISTEN = ('10', '15', '20')
def gain(src, ang, grid):
    """complex; below 150 Hz it runs out to nothing"""
    g = np.log10(np.maximum(grid, 1.0)); x = np.log10([40.0] + WG[src]['freq_hz'])
    return 10 ** (np.interp(g, x, [0.0] + WG[src]['gain_db'][ang]) / 20) * np.exp(-1j * np.radians(np.interp(g, x, [0.0] + WG[src]['later_deg'][ang])))
power_mean_db = lambda hs: 10 * np.log10(np.mean([np.abs(h) ** 2 for h in hs], axis=0))
WG_GAIN = power_mean_db([gain('woofer', a, f) for a in LISTEN])
_nb = len(WG['woofer']['box_level_db'])                # a plain box against a small source in an endless wall: -6 dB at the bottom, where the sound goes all round
BOXES = np.interp(np.log10(f), np.log10([40.0] + WG['woofer']['freq_hz'][:_nb]), [-6.0] + WG['woofer']['box_level_db'])
BS = BOXES + WG_GAIN                                   # the same for this front, for the line model
# ---------- the first-test DSP presets (woofer channel = LF, tweeter channel = HF); free-standing, 0.5 m or more from any wall
# Program 1. Values fitted to the estimate at 10 to 25 degrees, with both stuffing models and both estimates of the tweeter, then
# rounded. Second voicing (2026-12-12): the bass peak sits on the line's tuning and is narrower (45 Hz, Q 1.4 before: it lifted 60 Hz as
# well and swung the cone), the tweeter goes half way to program 2's treble (-7.5 dB and +3 dB at 9 kHz before). The waveguide lifts the woofer by 2-5 dB from 450 Hz up, on top of the front's own step, so the high shelf is deep (1-3 dB since 2026-12-17).
# Bass end, 2026-12-13 (35 Hz, peak 43 Hz Q 2 before): set so that the cone goes equally far near 37 Hz and near 55 Hz, 4.5 mm at full volume (11 V).
# +2 dB at 30 Hz, +1.6 dB at 35 Hz, +0.7 dB at 40 Hz, within 0.3 dB from 45 Hz up.
# The same day a lift of 1.5 dB at 170 Hz: from 100 to 250 Hz the mean deviation falls from 0.95 to 0.6 dB (both stuffing models and Hornresp).
# Head on the ES curve, 2026-12-17: it lifts the woofer about 1 dB less at 450-550 Hz and 2 dB less at 1.5 kHz, and its edge no longer takes
# level away near 2.3 kHz straight in front, so the woofer and the tweeter would meet near 2.35 kHz instead of 3.2 kHz. Shelf -8.5 dB
# (-9.5 before); the lift moves from 3 kHz (+5 dB, Q 0.5) to 1.8 kHz (+4 dB, Q 1.4), where the trough now is. Found on a grid of the shelf's
# gain and the lift's frequency, gain and Q, on the same weighing of seat, angles, both tweeter estimates and +-0.05 ms; on the head before,
# the same grid kept the lift at 3 kHz and +5 dB.
SHELF = 0.0; OVERTONE = 300.0
LF = [('high-pass Butterworth 24 dB/oct (two sections)', 'hp', 33.0, 0.0, 0.5412), ('', 'hp', 33.0, 0.0, 1.3066),
      ('bass peak, just below the line\'s tuning', 'peq', 40.0, 3.0, 1.7), ('low shelf: 0 dB, for adjusting the bass to the room', 'ls', 220.0, SHELF, 0.9),
      ('lift where the mouth works against the cone', 'peq', 170.0, 1.5, 2.0),
      ('cut for the line\'s overtone (mouth in step with the cone near 270 Hz, and the shelf\'s own rise beside it)', 'peq', OVERTONE, -7.0, 3.0),
      ('high shelf: the front, the waveguide and SICA\'s tilt together', 'hs', 450.0, -8.5, 1.2),
      ('lift for the trough that SICA\'s woofer and the low-pass leave at 1.3-2 kHz', 'peq', 1800.0, 4.0, 1.4),
      ('low-pass Linkwitz-Riley 24 dB/oct (two sections)', 'lp', 3000.0, 0.0, 0.7071), ('', 'lp', 3000.0, 0.0, 0.7071)]
HF = [('high-pass Linkwitz-Riley 24 dB/oct (two sections)', 'hp', 3000.0, 0.0, 0.7071), ('', 'hp', 3000.0, 0.0, 0.7071),
      ('top lift (SICA\'s tweeter falls 5-6 dB from 4 to 10 kHz on its axis)', 'hs', 10000.0, 5.0, 0.7)]
HF_LEVEL = -7.5
# Program 2 is SICA's network in DSP form. SICA made it for a plain box, so it needs the waveguide's share taken off as well.
P2_FRONT = [('high shelf: what this front and the waveguide add', 'hs', 450.0, -4.0, 1.2)]     # -4.5 until 2026-12-17 (head before the ES curve)
P2_TWEETER_CUT = 1.0
def analog(sec, shelf=None):
    _, t, f0, g, q = sec
    if t == 'ls' and shelf is not None: g = shelf
    return {'hp': lambda: hp2(f0, q), 'lp': lambda: lp2(f0, q), 'peq': lambda: peq(f0, g, q), 'hp1': lambda: s_(f0) / (s_(f0) + 1),
            'ls': lambda: low_shelf(f0, g, q), 'hs': lambda: high_shelf(f0, g, q)}[t]()
def chain(secs, shelf=None):
    h = np.ones_like(f, dtype=complex)
    for sct in secs: h = h * analog(sct, shelf)
    return h
def rbj(sec, shelf=None):                              # RBJ Audio-EQ-Cookbook biquads at 48 kHz, a0 = 1
    _, t, f0, g, q = sec
    if t == 'ls' and shelf is not None: g = shelf
    if t == 'hp1':                                     # first order, bilinear transform with pre-warping
        k = np.tan(np.pi * f0 / FS); return [1 / (1 + k), -1 / (1 + k), 0.0], [1.0, (k - 1) / (k + 1), 0.0]
    w0 = 2 * np.pi * f0 / FS; cs, sn = np.cos(w0), np.sin(w0); al = sn / (2 * q); A = 10 ** (g / 40); sA = np.sqrt(A)
    if t == 'hp': b = [(1 + cs) / 2, -(1 + cs), (1 + cs) / 2]; a = [1 + al, -2 * cs, 1 - al]
    elif t == 'lp': b = [(1 - cs) / 2, 1 - cs, (1 - cs) / 2]; a = [1 + al, -2 * cs, 1 - al]
    elif t == 'peq': b = [1 + al * A, -2 * cs, 1 - al * A]; a = [1 + al / A, -2 * cs, 1 - al / A]
    elif t == 'ls':
        b = [A * ((A + 1) - (A - 1) * cs + 2 * sA * al), 2 * A * ((A - 1) - (A + 1) * cs), A * ((A + 1) - (A - 1) * cs - 2 * sA * al)]
        a = [(A + 1) + (A - 1) * cs + 2 * sA * al, -2 * ((A - 1) + (A + 1) * cs), (A + 1) + (A - 1) * cs - 2 * sA * al]
    else:
        b = [A * ((A + 1) + (A - 1) * cs + 2 * sA * al), -2 * A * ((A - 1) + (A + 1) * cs), A * ((A + 1) + (A - 1) * cs - 2 * sA * al)]
        a = [(A + 1) - (A - 1) * cs + 2 * sA * al, 2 * ((A - 1) - (A + 1) * cs), (A + 1) - (A - 1) * cs - 2 * sA * al]
    return [x / a[0] for x in b], [1.0] + [x / a[0] for x in a[1:]]
def digital(secs, shelf=None):
    z = np.exp(1j * 2 * np.pi * f / FS); h = np.ones_like(f, dtype=complex)
    for sct in secs:
        b, a = rbj(sct, shelf); h = h * (b[0] + b[1] / z + b[2] / z ** 2) / (a[0] + a[1] / z + a[2] / z ** 2)
    return h
def shelf_S(g, q):                                     # RBJ shelf slope S equivalent to Q (some tools ask for S)
    A = 10 ** (g / 40); return 1 / ((1 / q ** 2 - 2) / (A + 1 / A) + 1)

summary = dict(driver='SICA 6.5 C 1.5 CP 8+8 ohm (Z004102)', amplifier_v_rms_max=V_AMP, full_volume_v_rms=V_MAX, xmax_mm=XMAX * 1e3, cases={})
EQ = chain(LF)
BASS = LF[:6]                                          # high-pass, bass peak, low shelf, lift at 170 Hz, cut at 300 Hz: the same in both programs
check = float(np.max(np.abs(20 * np.log10(np.abs(digital(LF)[f < 2500])) - 20 * np.log10(np.abs(EQ[f < 2500])))))
print('digital vs analog filters below 2.5 kHz: max difference %.2f dB' % check)
MIDBAND = 20 * np.log10(rho * DRV['Bl'] * 2.83 * DRV['Sd'] / (2 * np.pi * DRV['Re'] * DRV['Mms']) / 20e-6)
W_PUB = np.interp(np.log10(f), np.log10(SICA['woofer_spl'][0]), SICA['woofer_spl'][1])    # SICA's published woofer, no filter
A_PUB = np.clip(np.log10(f / 350.0) / np.log10(600.0 / 350.0), 0, 1)
def sica_box():
    """The driver by its Thiele-Small values in SICA's test box (18 litres, vented, 55 Hz), half space, 2.83 V, dB at 1 m."""
    s = 1j * w; Cab = 0.018 / (rho * c ** 2); Map = 1 / ((2 * np.pi * 55) ** 2 * Cab); Zb = 1 / (s * Cab + 1 / (s * Map) + 2 * np.pi * 55 * Cab / 7)
    Ze = coil(w); Zm = s * DRV['Mms'] + DRV['Rms'] + 1 / (s * DRV['Cms']) + DRV['Sd'] ** 2 * Zb
    U = 2.83 * DRV['Bl'] / Ze / (Zm + DRV['Bl'] ** 2 / Ze) * DRV['Sd'] * (1 - Zb / (s * Map))
    return 20 * np.log10(np.abs(rho * s * U / (2 * np.pi)) / 20e-6)
# SICA's measured curve minus that prediction (with the box's own step): it confirms the levels. What is left above 250 Hz is the real
# cone and is carried over to this speaker, coming in between 120 and 250 Hz.
DEV = W_PUB - (sica_box() + BOXES); REAL_CONE = DEV * np.clip(np.log10(f / 120.0) / np.log10(250.0 / 120.0), 0, 1)
def whole(r):
    """The woofer without DSP on the whole f grid, 2.83 V, 1 m: this model (line and front, absolute level) below 350 Hz; above
    600 Hz SICA's published curve plus what the waveguide adds; cross-faded between."""
    return (1 - A_PUB) * (r['spl'] + BS + REAL_CONE) + A_PUB * (W_PUB + WG_GAIN)
GAIN = 20 * np.log10(np.abs(EQ)); HEAD = float(GAIN.max())
for model in ('rigid', 'miki'):
    for fill in (0.0, 0.3, 0.5, 1.0, 2.0):
        kw = dict(R_dense=R_CAGE, fill=fill, model=model)
        r = simulate(**kw); rv = simulate(V=V_MAX, **kw)
        z = np.abs(r['Z']); y0 = whole(r); y0 = y0 - np.mean(band(y0, 600, 1200))
        case = dict(model=model, share_of_planned_resistivity=fill,
                    z_peaks=[(round(float(f[i]), 1), round(float(z[i]), 1)) for i in range(1, len(f) - 1) if z[i] > z[i - 1] and z[i] > z[i + 1] and f[i] < 400],
                    z_dips=[(round(float(f[i]), 1), round(float(z[i]), 1)) for i in range(1, len(f) - 1) if z[i] < z[i - 1] and z[i] < z[i + 1] and f[i] < 1000],
                    z_max_140_170=round(float(band(z, 140, 170).max()), 1),
                    no_dsp_re_600_1200_hz={q: round(at(y0, q), 1) for q in (30, 35, 40, 45, 50, 60, 80, 100, 150, 200, 250, 300)},
                    spread_60_250_db_half_space=round(float(np.ptp(band(r['spl'], 60, 250))), 1))
        raw = whole(r); y = raw + GAIN; mid = np.mean(band(y, 600, 1200))
        flat = min((float(np.std(band(raw + 20 * np.log10(np.abs(chain(LF, sh))), 60, 1500))), float(sh)) for sh in np.arange(-4, 10.01, 0.5))
        xf = rv['x'] * np.abs(EQ) * 10 ** (-HEAD / 20)
        lvl = r['spl'] + BS + REAL_CONE + GAIN + 20 * np.log10(V_MAX / 2.83) - HEAD
        case['preset'] = dict(headroom_db=round(HEAD, 1),
                              response_re_600_1200_hz={q: round(float(at(y, q) - mid), 1) for q in (30, 35, 40, 45, 50, 60, 80, 100, 150, 200, 300, 500, 800, 1000, 1500)},
                              flattest_low_shelf_db=flat[1],
                              bass_50_150_above_600_1200_db=round(float(np.mean(band(y, 50, 150)) - mid), 1),
                              cone_travel_peak_full_volume_mm=round(float(band(xf, 10, 300).max() * 1e3), 2),
                              at_hz=round(float(f[(f >= 10) & (f <= 300)][band(xf, 10, 300).argmax()]), 1),
                              loudest_45_300_db_1m=round(float(band(lvl, 45, 300).min()), 1),
                              mouth_air_speed_peak_full_output_m_s=round(float(band(rv['v_mouth'] * np.abs(EQ) * 10 ** (-HEAD / 20), 15, 300).max()), 1))
        _v = np.interp(np.geomspace(48, 350, 300), f, y - mid); case['preset']['evenness_48_350_hz_db'] = dict(lowest=round(float(_v.min()), 1), highest=round(float(_v.max()), 1), rms=round(float(np.sqrt((_v ** 2).mean())), 1))
        summary['cases']['%s_%d_percent' % (model, round(100 * fill))] = case
# group delay of cone + mouth (complex sum), rigid, filling as planned, preset
kw = dict(R_dense=R_CAGE, fill=1.0, model='rigid')
# the line's overtone near 280 Hz: what the dense filling does and what the filter does (docs/calculations.md)
_even = lambda s: 1000.0 if FILL[0]['s_from_m'] < s <= FILL[-1]['s_to_m'] else 0.0
_bare = [x for x in LF if not (x[1] == 'peq' and x[2] == OVERTONE)]; summary['overtone_280_hz'] = {}
for _m in ('rigid', 'miki'):
    for _n, _fill, _sec in (('even_fill_1000_no_filter', _even, _bare), ('planned_fill_no_filter', None, _bare), ('even_fill_1000_with_filter', _even, LF), ('planned_fill_with_filter', None, LF)):
        _y = whole(simulate(model=_m, fill_map=_fill)) + 20 * np.log10(np.abs(chain(_sec))); _y = _y - np.mean(band(_y, 600, 1200))
        summary['overtone_280_hz'][_m + '_' + _n] = dict(highest_230_330_hz_db=round(float(band(_y, 230, 330).max()), 1), lowest_340_470_hz_db=round(float(band(_y, 340, 470).min()), 1))
# complex pressure of cone + mouth (simulate() returns levels only)
def pressure(E, **kw):
    A, B, C, D = np.ones_like(w, dtype=complex), np.zeros_like(w, dtype=complex), np.zeros_like(w, dtype=complex), np.ones_like(w, dtype=complex)
    done = False
    for sm, l, S in PIECES:
        if not done and sm > S_DENSE:
            A, B, C, D = A, A * kw['R_dense'] + B, C, C * kw['R_dense'] + D; done = True
        sig = fill_at(sm, kw['fill'])
        a, b, cc, d = seg_matrix(S, l, sig, kw['model']); A, B, C, D = A * a + B * cc, A * b + B * d, C * a + D * cc, C * b + D * d
    S_end = PIECES[-1][2]; ka = w / c * np.sqrt(S_end / np.pi); Zr = rho * c / S_end * (ka ** 2 / 2 + 1j * 0.85 * ka)
    Zin = (A * Zr + B) / (C * Zr + D); H = 1 / (C * Zr + D); Ze = DRV['Re'] + 1j * w * DRV['Le']
    Zm = DRV['Rms'] + 1j * w * DRV['Mms'] + 1 / (1j * w * DRV['Cms']) + DRV['Sd'] ** 2 * Zin
    u = E * DRV['Bl'] * 2.83 / Ze / (Zm + DRV['Bl'] ** 2 / Ze); Ud = DRV['Sd'] * u; pref = 1j * w * rho / (2 * np.pi)
    return pref * Ud * (1 - H * np.exp(-1j * w / c * DELTA_MOUTH) / (1 + DELTA_MOUTH))
pc = pressure(EQ, **kw); gd = -np.gradient(np.unwrap(np.angle(pc)), w) * 1e3
summary['group_delay_ms_rigid_program_1'] = {q: round(at(gd, q), 1) for q in (35, 40, 50, 60, 80, 100, 150, 200)}
# what the woofer channel presents to the amplifier
r = simulate(**kw); z = np.abs(r['Z'])
summary['woofer_impedance_ohm'] = {q: round(at(z, q), 1) for q in (20, 26, 30, 39, 50, 67, 100, 200, 500, 1000, 2000, 3000)}
summary['woofer_impedance_min'] = (round(float(f[(f > 100) & (f < 3000)][band(z, 100, 3000).argmin()]), 0), round(float(band(z, 100, 3000).min()), 2))
summary['midband_sensitivity_2_83V_1m_half_space_db'] = round(float(MIDBAND), 1)
# stuffing: the amounts by zone are in analysis/padding/padding.json
K2 = 1.736e-9                                          # Pelegrinis, Horoshenkov & Burnett (2015): sigma = K2 rho^2 / d^2
def g_per_l(sigma, denier): d = 10.13e-6 * np.sqrt(denier); return np.sqrt(sigma * d * d / K2)
summary['stuffing'] = dict(cage_resistance_pa_s_m3=R_CAGE, cage='rockwool on the cage hooks, air passes at its sides (analysis/padding/airflow.json)',
                           light_fill=FILL,
                           light_fill_g_per_l={'%d denier' % dn: {str(int(s_)): round(float(g_per_l(s_, dn)), 1) for s_ in (500, 1000, 4000)} for dn in (4, 6, 7, 15)})
# No limiter, by choice (2026-12-12 and 2026-12-15): instead the fixed level in the program caps the whole range at 11 V, and the cone stays inside SICA's Xmax (4.5 mm,
# 10 % distortion). SICA's outer mark is X var, 8 mm: half the force factor or half the compliance left. Without that level the amplifier's 15.5 V moves the cone 6.3 mm;
# driven into a square wave (first harmonic 4 / pi higher) it reaches X var.
XVAR = 8.0e-3
summary['cone_travel_peak_mm'] = dict(sica_xmax=4.5, sica_xvar=8.0, full_volume_v=V_MAX,
    program_1={k: v['preset']['cone_travel_peak_full_volume_mm'] for k, v in summary['cases'].items()},
    level_not_set_amplifier_at_15_5_v={k: round(v['preset']['cone_travel_peak_full_volume_mm'] * V_AMP / V_MAX, 2) for k, v in summary['cases'].items()},
    level_not_set_amplifier_clipping={k: round(v['preset']['cone_travel_peak_full_volume_mm'] * V_AMP / V_MAX * 4 / np.pi, 2) for k, v in summary['cases'].items()},
    no_program_no_level_15_5_v={q: round(at(simulate(V=V_AMP, **kw)['x'] * 1e3, q), 1) for q in (15, 20, 25, 30, 33, 35, 40, 50)},
    wool_in_the_cage={k: {n: round(float(band(simulate(V=V_MAX, R_dense=float(v['50 Hz'][0]), model=n)['x'] * np.abs(EQ) * 10 ** (-HEAD / 20) * 1e3, 10, 300).max()), 2) for n in ('rigid', 'miki')} for k, v in FLOW['added_impedance'].items()})
# where SICA's 91 dB go: levels at 2.83 V, 1 m, averaged over the band (docs/calculations.md)
_m = lambda y, a, b: round(float(np.mean(band(y, a, b))), 1); _raw = whole(simulate(**kw))
summary['sensitivity_2_83v_1m_db'] = {n: dict(sica_woofer_curve=_m(W_PUB, a, b), this_speaker_no_filters=_m(_raw, a, b), program_1_filters=_m(GAIN, a, b), this_speaker_program_1=_m(_raw + GAIN, a, b),
                                             sica_crossover_in_sica_box=_m(np.interp(np.log10(f), np.log10(SICA['sys_sum'][0]), SICA['sys_sum'][1]), a, b))
                                      for n, a, b in (('bass_60_200_hz', 60, 200), ('midrange_600_1200_hz', 600, 1200))}
summary['sica_curve_minus_driver_data_db'] = {q: round(at(DEV, q), 1) for q in (60, 80, 100, 160, 200, 250, 300, 400, 500, 600, 800, 1000, 1250)}
# for check_os_lem.py, which knows only a plain inductance: the empty line once more with SICA's 0.44 mH
_z = np.abs(simulate(fill=0.0, Ze=DRV['Re'] + 1j * w * DRV['Le'])['Z']); _i = range(1, len(f) - 1)
summary['empty_line_plain_inductance_hz'] = dict(peaks=[round(float(f[i]), 1) for i in _i if _z[i] > max(_z[i - 1], _z[i + 1]) and f[i] < 420],
                                                 dips=[round(float(f[i]), 1) for i in _i if _z[i] < min(_z[i - 1], _z[i + 1]) and f[i] < 420])
# and its curves, empty and filled, for the same script and for check_hornresp.py
_q = np.geomspace(25, 300, 160); _at = lambda y, n: [round(float(v), n) for v in np.interp(_q, f, y)]
_lc = dict(note='line model with SICA\'s plain 0.44 mH, 2.83 V rms, half space, 1 m, cone travel as peak: for check_os_lem.py and check_hornresp.py', full_volume_v=float(V_MAX), freq_hz=[round(float(q), 3) for q in _q], program_1_db=_at(GAIN - HEAD, 3))
for _n, _k in (('empty', dict(fill=0.0)), ('rigid', dict(model='rigid')), ('miki', dict(model='miki'))):
    _r = simulate(Ze=DRV['Re'] + 1j * w * DRV['Le'], **_k); _lc[_n] = dict(level_db=_at(_r['spl'], 2), travel_mm=_at(_r['x'] * 1e3, 4), impedance_ohm=_at(np.abs(_r['Z']), 2))
# as Hornresp sees it: cone and mouth equally far away; 0, half, planned and double filling
_lc['mouth_at_the_cone'] = {}
for _fl, _nm in ((0.0, 'empty'), (0.5, 'half'), (1.0, 'filled'), (2.0, 'double')):
    for _m in ('rigid', 'miki'):
        _r = simulate(fill=_fl, model=_m, Ze=DRV['Re'] + 1j * w * DRV['Le'], path=0.0)
        _lc['mouth_at_the_cone'][_nm + '_' + _m] = dict(level_db=_at(_r['spl'], 2), travel_mm=_at(_r['x'] * 1e3, 4), impedance_ohm=_at(np.abs(_r['Z']), 2))
json.dump(_lc, open(os.path.join(OUT, 'line_curves.json'), 'w'))
# DSP preset table, with biquad coefficients (a0 = 1, standard sign; SigmaStudio's custom biquad may want a1, a2 negated)
def table(secs, shelf=None):
    rows = []
    for sct in secs:
        b, a = rbj(sct, shelf); name, t, f0, g, q = sct
        if t == 'ls' and shelf is not None: g = shelf
        rows.append(dict(stage=name or '(second section of the line above)', type=t, f_hz=f0, gain_db=g, q=q,
                         shelf_slope_S=round(float(shelf_S(g, q)), 3) if t in ('ls', 'hs') else None,
                         b=[round(float(x), 10) for x in b], a=[round(float(x), 10) for x in a]))
    return rows
summary['placement'] = 'free-standing, at least 0.5 m from any wall'
summary['dsp'] = dict(sample_rate_hz=FS, lf=table(LF), lf_headroom_db=round(HEAD, 1), hf=table(HF), hf_level_db=HF_LEVEL,
                      hf_level_note='relative to the LF channel; both channels also get the common headroom cut')
print(json.dumps({k: v for k, v in summary.items() if k not in ('cases', 'dsp')}, indent=1))
for k in ('rigid_100_percent', 'miki_100_percent', 'rigid_0_percent', 'rigid_50_percent', 'rigid_200_percent'):
    cs_ = summary['cases'][k]
    print(k, 'Zpk', cs_['z_peaks'][:4], 'Zdip', cs_['z_dips'][:3], 'Z140-170 max', cs_['z_max_140_170'], 'spread', cs_['spread_60_250_db_half_space'])
    print('   preset 1:', cs_['preset'])
print('DSP LF headroom', summary['dsp']['lf_headroom_db'])
for row in summary['dsp']['lf'] + summary['dsp']['hf']: print(row)


# ---------- charts 1-3: bass, cone travel, impedance (palette: reference slots 1-4, validated; every line also labelled)
# The same thing has the same look in every chart but the filter chart: blue, solid = the speaker as planned; orange, dotted = the same with
# the filling worked out a second way; grey, dashed = the comparison. The README's text goes by these names: change both together.
C1, C2, C3, C4, GREY, INK, INK2 = '#257de0', '#f47230', '#00b894', '#f2a600', '#9c9c9c', '#191919', '#666666'
plt.rcParams.update({'font.size': 10, 'axes.edgecolor': '#cccccc', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#eeeeee', 'grid.linewidth': 0.8})
def axlog(ax, lo, hi):
    ax.set_xscale('log'); ax.set_xlim(lo, hi)
    ticks = [t for t in (20, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500, 1000, 2000, 3000, 5000, 10000, 20000) if lo <= t <= hi]
    ax.set_xticks(ticks); ax.set_xticklabels([('%dk' % (t // 1000)) if t >= 1000 else str(t) for t in ticks]); ax.minorticks_off()
def label(ax, x, y, text, col):
    ax.annotate(text, (x, y), xytext=(4, 0), textcoords='offset points', color=INK, fontsize=9, va='center',
                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec=col, lw=1))
km = dict(kw, model='miki')
RAW_R, RAW_M = whole(simulate(**kw)), whole(simulate(**km))            # woofer without DSP, both stuffing models
# 1 woofer channel to 1.5 kHz, relative to 600-1200 Hz
fig, ax = plt.subplots(figsize=(9, 4.8))
y0 = RAW_R - np.mean(band(RAW_R, 600, 1200))
y1 = RAW_R + GAIN - np.mean(band(RAW_R + GAIN, 600, 1200)); y2 = RAW_M + GAIN - np.mean(band(RAW_M + GAIN, 600, 1200))
ax.plot(f, y0, color=GREY, lw=2, ls=(0, (4, 2)), label='no filters at all: the woofer in this speaker as it is')
ax.plot(f, y1, color=C1, lw=2, label='with program 1: what you should hear')
ax.plot(f, y2, color=C2, lw=2, ls=(0, (1, 1.5)), label='with program 1, filling worked out a second way')
axlog(ax, 20, 1500); ax.set_ylim(-24, 9); ax.axhline(0, color='#bbbbbb', lw=1)
label(ax, 70, at(y0, 70), 'no filters', GREY); label(ax, 80, at(y1, 80) + 1.8, 'program 1', C1); label(ax, 150, at(y2, 150) - 2.0, 'second way', C2)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('level against the midrange, 600-1200 Hz (dB)')
ax.set_title('1  Woofer and mouth together: how loud each note is (estimate, free-standing)', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a1_bass_response.png'), dpi=110); plt.close(fig)
# 2 cone travel at full output
fig, ax = plt.subplots(figsize=(9, 4.6))
xr = simulate(V=V_MAX, **kw)['x'] * np.abs(EQ) * 10 ** (-HEAD / 20) * 1e3
xm_ = simulate(V=V_MAX, **km)['x'] * np.abs(EQ) * 10 ** (-HEAD / 20) * 1e3
xn = xr * V_AMP / V_MAX
x0 = simulate(V=V_AMP, **kw)['x'] * 1e3
ax.plot(f, x0, color=C4, lw=2, ls=(0, (6, 2, 1, 2)), label='the board without its program, 15.5 V: never do this')
ax.plot(f, xn, color=GREY, lw=2, ls=(0, (4, 2)), label='program 1, but level not set: the amplifier\'s whole 15.5 V')
ax.plot(f, xr, color=C1, lw=2, label='program 1 at full volume, level set to 11 V: as planned')
ax.plot(f, xm_, color=C2, lw=2, ls=(0, (1, 1.5)), label='as planned, filling worked out a second way')
for mark, text in ((4.5, '4.5 mm: distortion reaches 10 % (SICA\'s X max)'), (8.0, '8 mm: the driver\'s own outer mark (SICA\'s X var)')):
    ax.axhline(mark, color=INK2, lw=1, ls='--'); ax.text(490, mark + 0.12, text, color=INK2, fontsize=9, ha='right')
axlog(ax, 20, 500); ax.set_ylim(0, 16)
label(ax, 42, 2.7, 'as planned', C1); label(ax, 43, 5.0, 'level not set', GREY); label(ax, 25.5, at(x0, 25.5) + 0.5, 'no program', C4)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('cone travel, each way from the middle (mm)')
ax.set_title('2  How far the cone moves at full volume', loc='left', fontsize=11, color=INK)
ax.legend(loc='upper right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a2_cone_travel.png'), dpi=110); plt.close(fig)
# 3 impedance: what the measurement should show, empty line vs filled
fig, ax = plt.subplots(figsize=(9, 4.4))
for fill, col, ls, nm in ((0.0, GREY, (0, (4, 2)), 'no filling: only the rockwool in the cage'), (0.5, C4, (0, (6, 2, 1, 2)), 'too little filling: half the planned resistance'),
                           (1.0, C1, '-', 'filling as planned'), (2.0, C3, (0, (1, 1.5)), 'too much filling: twice the planned resistance')):
    zz = np.abs(simulate(R_dense=R_CAGE, fill=fill, model='rigid')['Z'])
    ax.plot(f, zz, color=col, lw=2, ls=ls, label=nm)
ax.axhline(DRV['Re'], color=INK2, lw=1, ls='--'); ax.text(16, 1.6, 'resistance of the bare coil wire: 5.1 Ω', color=INK2, fontsize=9)
axlog(ax, 15, 1000); ax.set_ylim(0, 85)
label(ax, 158, 27, 'no filling: sharp peak near 155 Hz', GREY); label(ax, 32, 77, 'no filling', GREY); label(ax, 30, 20.5, 'too little', C4)
label(ax, 15.2, 14.5, 'as planned', C1); label(ax, 43, 17, 'too much', C3)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('woofer impedance |Z| (Ω)')
ax.set_title('3  Woofer impedance: how to see whether the filling is right', loc='left', fontsize=11, color=INK)
ax.legend(loc='upper right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a3_impedance.png'), dpi=110); plt.close(fig)
# 6 the loudest level, and 7 cone and mouth apart: the line model only, so no further up than 300 Hz
F_IN = np.abs(EQ) * 10 ** (-HEAD / 20); lev = lambda r, v=1.0: r['spl'] + BS + REAL_CONE + 20 * np.log10(v)
loud_r, loud_m = lev(simulate(V=V_MAX, **kw), F_IN), lev(simulate(V=V_MAX, **km), F_IN)
loud_max = np.maximum(*(lev(r_, np.minimum(1.0, XMAX / r_['x'])) for r_ in (simulate(V=V_AMP, **kw), simulate(V=V_AMP, **km))))      # every note by itself: 15.5 V or 4.5 mm, whichever comes first; the higher of the two filling models
summary['loudest_level_db_1m'] = {n: {q: round(at(y, q), 1) for q in (30, 35, 40, 45, 50, 60, 80, 100, 150, 200)} for n, y in
                                  (('program_1_rigid', loud_r), ('program_1_miki', loud_m), ('limit_of_driver_and_amplifier', loud_max))}
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.plot(f, loud_max, color=GREY, lw=2, ls=(0, (4, 2)), label='the most this driver and amplifier can give cleanly, whatever the filters')
ax.plot(f, loud_r, color=C1, lw=2, label='program 1 at full volume, level set to 11 V: as planned')
ax.plot(f, loud_m, color=C2, lw=2, ls=(0, (1, 1.5)), label='as planned, filling worked out a second way')
axlog(ax, 25, 300); ax.set_ylim(70, 108)
label(ax, 54, at(loud_max, 70) + 3.2, 'the most possible', GREY); label(ax, 37, at(loud_r, 37) - 2.5, 'as planned', C1)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('sound level at 1 m (dB)')
ax.set_title('6  The loudest clean level of one speaker at 1 m (estimate, free-standing)', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a6_loudest_level.png'), dpi=110); plt.close(fig)
_r = simulate(**kw); mid1 = float(np.mean(band(RAW_R + GAIN, 600, 1200))); rel = lambda y: y + BS + REAL_CONE + GAIN - mid1
summary['cone_and_mouth_program_1_db'] = {q: dict(cone=round(at(rel(_r['cone']), q), 1), mouth=round(at(rel(_r['mouth']), q), 1), both=round(at(rel(_r['spl']), q), 1)) for q in (35, 40, 45, 50, 60, 80, 100, 150, 200, 250, 270, 300)}
fig, ax = plt.subplots(figsize=(9, 4.4))
ax.plot(f, rel(_r['cone']), color=C4, lw=2, ls=(0, (6, 2, 1, 2)), label='the front of the cone alone')
ax.plot(f, rel(_r['mouth']), color=C3, lw=2, ls=(0, (4, 2)), label='the mouth of the pipe alone')
ax.plot(f, rel(_r['spl']), color=C1, lw=2, label='both together: what you hear')
axlog(ax, 25, 300); ax.set_ylim(-30, 8); ax.axhline(0, color='#bbbbbb', lw=1)
label(ax, 34, at(rel(_r['cone']), 34) - 2.5, 'cone', C4); label(ax, 75, at(rel(_r['mouth']), 75) - 2.5, 'mouth', C3); label(ax, 62, at(rel(_r['spl']), 62) + 2.4, 'both together', C1)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('level against the midrange, 600-1200 Hz (dB)')
ax.set_title('7  Who makes the bass: the cone and the mouth of the pipe (program 1)', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a7_cone_and_mouth.png'), dpi=110); plt.close(fig)
print('sensitivity:', summary['sensitivity_2_83v_1m_db']); print('cone travel:', summary['cone_travel_peak_mm'])
print('cone and mouth:', summary['cone_and_mouth_program_1_db']); print('loudest:', summary['loudest_level_db_1m'])
print('mouth against cone, degrees:', {q: round(at(_r['ph_rel'], q)) for q in (35, 40, 45, 50, 60, 80, 100, 120, 150, 200, 250, 270, 300)})

# ---------- whole range on SICA's published curves: the crossover region, SICA's own network, the two presets
# From here on f is a linear grid to 96 kHz (needed for the minimum-phase step); the filter functions read the global f.
FSX, NX = 192000.0, 1 << 17
f_main = f; f = np.arange(NX // 2 + 1) * FSX / NX; f[0] = 1e-3
jwx = 2j * np.pi * f; sx = 2j * np.pi * np.maximum(f, 1.0)
dBx = lambda h: 20 * np.log10(np.abs(h) + 1e-30)
atx = lambda y, q: float(np.interp(q, f, y))
def pub_db(name, lo_slope, hi_slope):
    """A published curve on the grid; beyond its range it continues at a fixed slope (dB/octave). 60.0 dB is the plot floor."""
    fq, v = SICA[name]; keep = v > 60.6; fq, v = fq[keep], v[keep]
    out = np.interp(np.log10(f), np.log10(fq), v); lo, hi = f < fq[0], f > fq[-1]
    out[lo] = v[0] + lo_slope * np.log2(np.maximum(f[lo], 0.5) / fq[0]); out[hi] = v[-1] - hi_slope * np.log2(f[hi] / fq[-1])
    return out
def minphase(db):
    ln = db / 20 * np.log(10); cep = np.fft.ifft(np.concatenate((ln, ln[-2:0:-1]))).real
    wdw = np.zeros(NX); wdw[0] = 1; wdw[1:NX // 2] = 2; wdw[NX // 2] = 1
    return np.exp(np.fft.fft(cep * wdw))[:NX // 2 + 1]
W_pub, T_pub = minphase(pub_db('woofer_spl', 24, 24)), minphase(pub_db('tweeter_spl', 12, 12))      # data sheet page 1: no filter
W_fil, T_fil, SUM_pub = minphase(pub_db('sys_woofer', 24, 36)), minphase(pub_db('sys_tweeter', 30, 12)), pub_db('sys_sum', 24, 12)   # page 3
def zfit(name, re0, fs0):
    """Complex driver impedance: a lumped model (Re, one resonance, a lossy inductance) fitted to the published |Z|."""
    fq, z = SICA[name]
    mdl = lambda p, x: p[0] + p[1] / (1 + 1j * p[2] * (x / p[3] - p[3] / x)) + p[4] * (2j * np.pi * x) ** p[5]
    p = least_squares(lambda p: np.log(np.abs(mdl(p, fq))) - np.log(z), [re0, 10, 3, fs0, 0.01, 0.7],
                      bounds=([3, 0.1, 0.2, fs0 * 0.7, 1e-6, 0.3], [9, 100, 20, fs0 * 1.3, 1, 1.0])).x
    return mdl(p, np.maximum(f, 1.0))
ZW, ZT = zfit('woofer_z', 5.5, 50.8), zfit('tweeter_z', 6.5, 1500.0)
# SICA's passive crossover ZC04102 (data sheet, last page): voltage at each driver for 1 V in.
# Schematic values; the 1.6 mH coil's resistance is not published: 0.5 ohm assumed.
Zsh = 3.3 + 1 / (sx * 4.7e-6); Zp = ZW * Zsh / (ZW + Zsh); NET_W = Zp / (0.5 + sx * 1.6e-3 + Zp)
Zt2 = 1 / (sx * 4.7e-6) + ZT; Zn = (sx * 0.36e-3) * Zt2 / (sx * 0.36e-3 + Zt2); NET_T = (Zn / (3.3 + 1 / (sx * 2.2e-6) + Zn)) * ZT / Zt2
CAP47 = sx * 47e-6 * ZT / (1 + sx * 47e-6 * ZT)                         # the 47 uF guard in series with the tweeter
# How far apart are woofer and tweeter? SICA's published sum against its two published filtered curves.
bx = (f >= 1500) & (f <= 5000)
OFF_ERR, OFF_POL, OFF_D = min((float(np.sqrt(np.mean((dBx(W_fil + pol * T_fil * np.exp(-jwx * d))[bx] - SUM_pub[bx]) ** 2))), pol, float(d))
                              for pol in (1, -1) for d in np.arange(-0.4e-3, 0.4001e-3, 0.005e-3))
# SICA's two pages disagree on the tweeter below 3 kHz. Second estimate: the filtered tweeter of page 3 with the network taken out.
T_alt = T_fil / np.where(np.abs(NET_T) > 1e-4, NET_T, 1e-4); lo_ = f < 1300; T_alt[lo_] = T_alt[np.searchsorted(f, 1300)] * (f[lo_] / 1300) ** 2
# Preset 2: SICA's network copied into DSP sections (magnitude and phase), fitted to NET_W and NET_T
def fit(model, target, p0, lo, hi, lo_hz, hi_hz):
    idx = np.where((f >= lo_hz) & (f <= hi_hz))[0]; idx = idx[np.unique(np.round(np.logspace(0, np.log10(len(idx) - 1), 160)).astype(int))]
    p = least_squares(lambda p: np.concatenate((dBx(model(p))[idx] - dBx(target)[idx], 0.08 * np.degrees(np.angle(model(p) / target))[idx])), p0, bounds=(lo, hi)).x
    return p, float(np.abs(dBx(model(p)) - dBx(target))[idx].max()), float(np.abs(np.degrees(np.angle(model(p) / target)))[idx].max())
copy_w = lambda p: [('SICA woofer network, section 1', 'hs', p[0], p[1], p[2]), ('SICA woofer network, section 2', 'hs', p[3], p[4], p[5]),
                    ('SICA woofer network, section 3 (low-pass 12 dB/oct)', 'lp', p[6], 0.0, p[7])]
copy_t = lambda p: [('SICA tweeter network, section 1 (high-pass 12 dB/oct)', 'hp', p[0], 0.0, p[1]), ('SICA tweeter network, section 2 (high-pass 6 dB/oct)', 'hp1', p[2], 0.0, 0.0),
                    ('SICA tweeter network, section 3', 'hs', p[3], p[4], p[5])]
pw, ew, phw = fit(lambda p: chain(copy_w(p)), NET_W, [440, -4, .7, 4700, -4, 1.0, 5300, .35], [150, -14, .2, 1500, -12, .2, 2500, .3], [1500, 0, 1.2, 9000, 6, 1.5, 20000, 1.5], 150, 6000)
pt, et, pht = fit(lambda p: chain(copy_t(p[:6])) * 10 ** (p[6] / 20), NET_T, [3400, 2.0, 1500, 8000, 12, .6, -12], [1500, .4, 500, 3000, 0, .2, -24], [6000, 3, 9000, 20000, 20, 1.2, 0], 1800, 16000)
rnd = lambda p: [float('%.3g' % v) for v in p]                          # what gets typed into SigmaStudio
COPY_W, COPY_T, COPY_T_LEVEL = P2_FRONT + copy_w(rnd(pw)), copy_t(rnd(pt[:6])), round(float(pt[6]) - P2_TWEETER_CUT, 1)
P1 = (chain(LF), chain(HF) * 10 ** (HF_LEVEL / 20))
P2 = (chain(BASS + COPY_W), chain(COPY_T) * 10 ** (COPY_T_LEVEL / 20))
# Does the tweeter need a limiter? Its voltage at full volume against what SICA's own crossover gives it at the rated 120 W (31 V).
_vt = {n: V_MAX * 10 ** (-HEAD / 20) * np.abs(P[1]) for n, P in (('program_1', P1), ('program_2', P2))}; _vs = np.sqrt(120 * 8.0) * np.abs(NET_T); _b = (f >= 700) & (f <= 20000)
summary['tweeter_v_at_full_volume'] = dict(sica_crossover_at_120_w={q: round(at(_vs, q), 1) for q in (3000, 5000, 10000, 20000)},
    **{n: dict({q: round(at(v, q), 1) for q in (3000, 5000, 10000, 20000)}, least_margin_to_sica_db=round(float(20 * np.log10(_vs[_b] / v[_b]).min()), 1)) for n, v in _vt.items()})
print('tweeter:', summary['tweeter_v_at_full_volume'])
# the woofer without DSP on this grid: level from whole() below 2.5 kHz and from the published curve above; phase from the published curve
WX = 10 ** (np.where(f <= 2500, np.interp(f, f_main, RAW_R), dBx(W_pub) + np.interp(f, f_main, WG_GAIN)) / 20) * np.exp(1j * np.angle(W_pub))
WX_DB = np.interp(f, f_main, WG_GAIN)                                   # WX holds the mean of the LISTEN angles; system() turns it to each angle
G_ANG = {a: (gain('woofer', a, f) / 10 ** (WX_DB / 20), gain('tweeter', a, f)) for a in ('0', '5', '10', '15', '20', '25', '30')}
QX = (40, 50, 60, 80, 100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 8000, 10000, 12000, 15000)
def system(preset, T=None, dsp_delay=0.0, angles=LISTEN, parts=False):
    """Sum of both channels in front of the speaker (power mean of the angles), relative to its own 600-1200 Hz level at the LISTEN angles.
    dsp_delay: tweeter delay set in the DSP. parts: also woofer and tweeter apart (dB, same reference) at LISTEN[0], where the
    two are compared for woofer_equals_tweeter_at_hz."""
    Wc = WX * preset[0]; Tc = (T_pub if T is None else T) * preset[1] * CAP47 * OFF_POL * np.exp(-jwx * (OFF_D + dsp_delay))
    S = power_mean_db([Wc * G_ANG[a][0] + Tc * G_ANG[a][1] for a in angles])
    mid = float(np.mean(power_mean_db([Wc * G_ANG[a][0] + Tc * G_ANG[a][1] for a in LISTEN])[(f >= 600) & (f <= 1200)]))
    a = LISTEN[0]; Wc, Tc = Wc * G_ANG[a][0], Tc * G_ANG[a][1]
    i = np.argmin(np.abs(dBx(Wc) - dBx(Tc)) + 1e3 * ((f < 1200) | (f > 5000)))
    out = (dict(level_600_1200_hz_db_2_83v=round(mid, 1), response_re_600_1200_hz={q: round(atx(S, q) - mid, 1) for q in QX},
                woofer_equals_tweeter_at_hz=int(round(float(f[i]), -1)), phase_apart_deg=int(round(float(np.degrees(np.angle((Tc / Wc)[i])))))), S - mid)
    return out + ((dBx(Wc) - mid, dBx(Tc) - mid),) if parts else out
# the README's conclusions: program 1 against program 2 at the seat, each note interval counting the same
def even(y, lo, hi):
    v = np.interp(np.geomspace(lo, hi, 400), f, y); return dict(lowest=round(float(v.min()), 1), highest=round(float(v.max()), 1), rms=round(float(np.sqrt((v ** 2).mean())), 1))
summary['program_1_against_program_2_db'] = {n: {lab: dict({'48_5000_hz': even(y, 48, 5000), '5000_15000_hz': even(y, 5000, 15000)}, equal_at_hz=r['woofer_equals_tweeter_at_hz'])
    for lab, kw_ in (('seat', {}), ('seat_other_sica_tweeter_curve', dict(T=T_alt)), ('seat_tweeter_0_05_ms_early', dict(dsp_delay=-0.05e-3)), ('seat_tweeter_0_05_ms_late', dict(dsp_delay=0.05e-3)), ('on_axis', dict(angles=('0',))))
    for r, y in (system(P, **kw_),)} for n, P in (('program_1', P1), ('program_2', P2))}
print('program 1 against 2:', json.dumps(summary['program_1_against_program_2_db'], indent=1))
sica_mid = float(np.mean(SUM_pub[(f >= 600) & (f <= 1200)]))
summary['whole_range'] = dict(
    note='Estimate on SICA\'s published curves; the woofer below 350 Hz from the line model (rigid, filling as planned). The waveguide\'s effect on the woofer and the tweeter is included (waveguide_gain.py), heard 10-20 degrees beside the axis. '
         'Levels are relative to each system\'s own 600-1200 Hz level.',
    sica_published_woofer_rise_db=dict(level_100_300_hz=round(float(np.mean(pub_db('woofer_spl', 24, 24)[(f >= 100) & (f <= 300)])), 1),
                                       level_800_2000_hz=round(float(np.mean(pub_db('woofer_spl', 24, 24)[(f >= 800) & (f <= 2000)])), 1)),
    sica_tweeter_no_filter_db={q: round(atx(dBx(T_pub), q), 1) for q in (2000, 3000, 4000, 5000, 6000, 8000, 10000, 12000, 15000)},
    sica_tweeter_two_estimates_db={q: [round(atx(dBx(T_pub), q), 1), round(atx(dBx(T_alt), q), 1)] for q in (1500, 2000, 2500, 3000, 3500, 4000, 5000, 8000, 10000)},
    sica_network_gain_db=dict(woofer={q: round(atx(dBx(NET_W), q), 1) for q in (200, 300, 500, 700, 1000, 1500, 2000, 3000, 4000, 6000, 8000)},
                              tweeter={q: round(atx(dBx(NET_T), q), 1) for q in (1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 8000, 10000, 12000, 15000)}),
    sica_published_minus_computed_db=dict(
        woofer={q: round(atx(dBx(W_fil) - dBx(W_pub) - dBx(NET_W), q), 1) for q in (200, 500, 1000, 2000, 3000, 4000, 5000)},
        tweeter={q: round(atx(dBx(T_fil) - dBx(T_pub) - dBx(NET_T), q), 1) for q in (1500, 2000, 2500, 3000, 3500, 4000, 5000, 8000, 10000, 15000)}),
    sica_published_system_re_600_1200_hz={q: round(atx(SUM_pub, q) - sica_mid, 1) for q in QX if q >= 60},
    acoustic_offset_from_sica_sum=dict(tweeter_later_than_woofer_ms=round(OFF_D * 1e3, 3), tweeter_polarity=OFF_POL, fit_rms_db_1500_5000_hz=round(OFF_ERR, 2)),
    preset_1=system(P1)[0], preset_1_other_tweeter_estimate=system(P1, T=T_alt)[0],
    preset_1_tweeter_delay_minus_0_05_ms=system(P1, dsp_delay=-0.05e-3)[0], preset_1_tweeter_delay_plus_0_05_ms=system(P1, dsp_delay=0.05e-3)[0],
    preset_1_by_angle_re_600_1200_hz={a: system(P1, angles=(a,))[0]['response_re_600_1200_hz'] for a in G_ANG},
    worst_200_5000_hz_db={n: {a: [round(float(v), 1) for v in (lambda y: (y.min(), y.max()))(system(P, angles=(a,))[1][(f >= 200) & (f <= 5000)])] for a in G_ANG} for n, P in (('preset_1', P1), ('preset_2', P2))},
    preset_2=system(P2)[0], preset_2_other_tweeter_estimate=system(P2, T=T_alt)[0],
    tweeter_drive_db_at_1000_1500_2000_hz=dict(sica_network=[round(atx(dBx(NET_T), q), 1) for q in (1000, 1500, 2000)],
                                               preset_1=[round(atx(dBx(P1[1]), q), 1) for q in (1000, 1500, 2000)],
                                               preset_2=[round(atx(dBx(P2[1]), q), 1) for q in (1000, 1500, 2000)]))
f_x = f; f = f_main                                                    # table() computes 48 kHz biquads; nothing there reads f, but keep the grids tidy
f = np.logspace(np.log10(1000), np.log10(16000), 300)
dig = lambda secs: float(np.max(np.abs(20 * np.log10(np.abs(digital(secs))) - 20 * np.log10(np.abs(chain(secs))))))
summary['digital_vs_analog_1_to_16_khz_max_db'] = dict(preset_1_woofer_to_3_khz=round(check, 2), preset_1_tweeter=round(dig(HF), 2), preset_2_tweeter=round(dig(COPY_T), 2))
f = f_main
summary['dsp_preset_2_sica_copy'] = dict(lf=table(BASS + COPY_W), hf=table(COPY_T), hf_level_db=COPY_T_LEVEL,
                                         lf_headroom_db=round(float(20 * np.log10(np.abs(chain(BASS + COPY_W))).max()), 1),
                                         fit_to_sica_network=dict(woofer_worst_db=round(ew, 2), woofer_worst_deg=round(phw), tweeter_worst_db=round(et, 2), tweeter_worst_deg=round(pht),
                                                                  bands_hz='woofer 150-6000, tweeter 1800-16000'))
f = f_x
json.dump(summary, open(os.path.join(OUT, 'acoustic_summary.json'), 'w'), indent=1)
wr = summary['whole_range']
print('\nwhole range:')
for k in ('sica_published_woofer_rise_db', 'acoustic_offset_from_sica_sum', 'sica_published_minus_computed_db', 'tweeter_drive_db_at_1000_1500_2000_hz'): print('  ', k, wr[k])
for k in ('preset_1', 'preset_1_other_tweeter_estimate', 'preset_1_tweeter_delay_minus_0_05_ms', 'preset_1_tweeter_delay_plus_0_05_ms', 'preset_2', 'preset_2_other_tweeter_estimate'):
    v = wr[k]; print('  %-38s' % k, ' '.join('%5.1f' % v['response_re_600_1200_hz'][q] for q in QX), '| equal at', v['woofer_equals_tweeter_at_hz'], 'Hz,', v['phase_apart_deg'], 'deg apart')
print('  %-38s' % 'sica published (its own box)', ' ' * 12 + ' '.join('%5.1f' % wr['sica_published_system_re_600_1200_hz'][q] for q in QX if q >= 60))
print('worst 200-5000 Hz by angle:', wr['worst_200_5000_hz_db'])
print('preset 2 fit:', summary['dsp_preset_2_sica_copy']['fit_to_sica_network'], 'tweeter level', COPY_T_LEVEL, '| digital vs analog:', summary['digital_vs_analog_1_to_16_khz_max_db'])
for row in summary['dsp_preset_2_sica_copy']['lf'][6:] + summary['dsp_preset_2_sica_copy']['hf']: print('  ', row['stage'], row['type'], row['f_hz'], row['gain_db'], row['q'])
# 4 filters: both presets against SICA's passive network (electrical)
fig, ax = plt.subplots(figsize=(9, 4.6)); sel = (f >= 20) & (f <= 20000); seln = (f >= 100) & (f <= 20000)
ax.plot(f[sel], dBx(P1[0])[sel], color=C1, lw=2, label='woofer, program 1')
ax.plot(f[sel], dBx(P1[1])[sel], color=C2, lw=2, label='tweeter, program 1')
ax.plot(f[sel], dBx(P2[0])[sel], color=C1, lw=1.6, ls=(0, (5, 2)), label='woofer, program 2 (SICA\'s crossover, adapted to this speaker)')
ax.plot(f[sel], dBx(P2[1])[sel], color=C2, lw=1.6, ls=(0, (5, 2)), label='tweeter, program 2 (SICA\'s crossover, adapted to this speaker)')
ax.plot(f[seln], dBx(NET_W)[seln], color=INK2, lw=1.2, ls=(0, (1, 1.5)), label='SICA\'s own crossover, made for a plain box')
ax.plot(f[seln], dBx(NET_T)[seln], color=INK2, lw=1.2, ls=(0, (1, 1.5)))
axlog(ax, 20, 20000); ax.set_ylim(-30, 8)
label(ax, 62, atx(dBx(P1[0]), 62), 'woofer', C1); label(ax, 11000, atx(dBx(P1[1]), 11000) - 2.0, 'tweeter', C2)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('what the filters do to the signal (dB)')
ax.set_title('4  The crossover filters: what goes to the woofer and to the tweeter', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower left', frameon=False, fontsize=8.5); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a4_dsp_filters.png'), dpi=110); plt.close(fig)
# 5 the whole range: what each setting should give in front of the speaker; below it, woofer and tweeter apart (5b)
fig, (ax, bx) = plt.subplots(2, 1, figsize=(9, 8.8), gridspec_kw=dict(height_ratios=(1, 0.9))); sel = (f >= 30) & (f <= 20000)
ax.plot(f[sel], system(P1, angles=('0',))[1][sel], color=C4, lw=1.4, label='program 1, heard exactly from the front')
ax.plot(f[sel], system(P1)[1][sel], color=C1, lw=2.2, label='program 1, 10-20 degrees beside the axis: your seat')
ax.plot(f[sel], system(P2)[1][sel], color=C3, lw=2, ls=(0, (6, 2, 1, 2)), label='program 2, 10-20 degrees beside the axis')
ax.plot(f[(f >= 60) & (f <= 19000)], (SUM_pub - sica_mid)[(f >= 60) & (f <= 19000)], color=INK2, lw=1.2, ls=(0, (1, 1.5)), label='SICA\'s crossover in SICA\'s test box (measured by SICA)')
axlog(ax, 30, 20000); ax.set_ylim(-12, 9); ax.axhline(0, color='#bbbbbb', lw=1)
label(ax, 8800, -4.4, 'program 1', C1); label(ax, 1150, 3.6, 'exactly from the front', C4)
label(ax, 62, system(P2)[1][np.searchsorted(f, 62)] + 1.2, 'program 2', C3)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('level against the midrange, 600-1200 Hz (dB)')
ax.set_title('5  The whole speaker, woofer and tweeter together (estimate, free-standing)', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower center', frameon=False, fontsize=9)
r1, s1, (w1, t1) = system(P1, parts=True); x1 = r1['woofer_equals_tweeter_at_hz']; XO = LF[-1][2]   # the low-pass, as the high-pass
bx.plot(f[sel], s1[sel], color='#c4c4c4', lw=4, label='together: the thick blue line above')
bx.plot(f[sel], w1[sel], color=C1, lw=1.6, label='woofer alone'); bx.plot(f[sel], t1[sel], color=C2, lw=1.6, label='tweeter alone')
bx.axvline(XO, color=INK2, lw=0.9, ls=(0, (2, 2))); bx.text(XO * 1.05, -27.5, 'both filters\nset to %.0f kHz' % (XO / 1000), fontsize=8.5, color=INK2)
bx.plot([x1], [atx(w1, x1)], 'o', color=INK, ms=7, zorder=5)
bx.annotate('equally loud at %.1f kHz' % (x1 / 1000), (x1, atx(w1, x1)), (x1 / 9, atx(w1, x1) - 9), fontsize=10, color=INK,
            arrowprops=dict(arrowstyle='-', color=INK, lw=0.8))
axlog(bx, 30, 20000); bx.set_ylim(-30, 8); bx.axhline(0, color='#bbbbbb', lw=1)
bx.set_xlabel('frequency (Hz)'); bx.set_ylabel('level against the midrange (dB)')
bx.set_title('5b  Program 1, %s\u00b0 beside the axis: woofer and tweeter apart, and where they meet' % LISTEN[0], loc='left', fontsize=11, color=INK)
bx.legend(loc='lower left', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a5_whole_range.png'), dpi=110); plt.close(fig)
f = f_main
print('charts written to', OUT)
