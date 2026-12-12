"""As-built acoustic estimate of the tl_v2 line and the first-test DSP settings (SICA 6.5 C 1.5 CP, Z004102), 1-D transfer-matrix model.

Reuses analysis/tl_model.py (driver data, same model class as Hornresp) and feeds it the line as built:
the 74 measured air cross-sections in tl_v2_report.json (audit stations), the driver magnet, the cage's
wool as a lumped flow resistance just behind the driver, light fill in s = 0.08-0.65 m, the finned mouth.
Stuffing: rigid-frame flow-resistivity model (as before) and, as a cross-check, Miki (1990).
ESTIMATE: bends treated as straight; fill values are assumptions until measured.

Above 300 Hz the line model knows nothing of the driver, so the whole-range part uses SICA's own published curves
(analysis/sica_z004102/curves.json, read from the data sheet's vector plots by sica_trace.py): woofer and tweeter
without filter, both impedances, and SICA's passive crossover ZC04102 measured in SICA's box. The waveguide is in
none of these: its effect on the woofer above about 600 Hz is left to the measurement.
Placement (2026-12-10): free-standing, at least 0.5 m from any wall. No near-wall variant.

Run: python analysis/tl_v2_acoustic.py   (writes analysis/acoustic_tl_v2/: acoustic_summary.json and charts a1-a5)
Prior art used: tl_model.py (textbook transfer matrix, the class of model Hornresp uses; Hornresp itself has no scripting),
Miki (1990) porous-material model, Pelegrinis, Horoshenkov & Burnett (2015) Kozeny-Carman flow resistivity of polyester fibre
(Garai & Pompoli 2005 rejected: that paper shows it does not fit), SICA ZC04102 passive crossover (preset 2 is its copy in DSP form),
RBJ Audio-EQ-Cookbook biquads, Linkwitz-Riley crossover, baffle step at 115/W (Olson; Linkwitz), minimum phase from a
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
REP = json.load(open(os.path.join(REPO, 'tl_v2_report.json')))
ST = REP['audit']['stations']
L_LINE = REP['audit']['line_length_mm'] / 1000.0
f = np.logspace(np.log10(10), np.log10(3000), 1200)
w = 2 * np.pi * f
V_MAX = 15.5                                 # V rms: about 30 W into 8 ohm, TPA3116D2 at a 24 V supply
XMAX = 4.5e-3
MAG = (0.039, 0.073, np.pi * 0.051 ** 2)      # magnet Ø102 x 34 mm, 45.5-79.5 mm behind the driver's front = s 39-73 mm
S_DENSE = 0.08                               # the cage's wool: lumped resistance where the air leaves the driver's back
S_FILL_END = 0.65                            # light fill ends at the run-3 wool holders (s = 650 mm)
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

def simulate(R_dense=29000.0, fill=1000.0, model='rigid', fill_end=S_FILL_END, filt=1.0, V=2.83, fill_map=None):
    """fill_map: optional function s -> sigma replacing the uniform light fill."""
    A = np.ones_like(w, dtype=complex); B = np.zeros_like(A); C = np.zeros_like(A); D = np.ones_like(A)
    dense_done = False
    for sm, l, S in PIECES:
        if not dense_done and sm > S_DENSE:
            A, B, C, D = A, A * R_dense + B, C, C * R_dense + D       # series resistance [[1, R], [0, 1]]
            dense_done = True
        sig = fill_map(sm) if fill_map else (fill if S_DENSE < sm <= fill_end else 0.0)
        a, b, cc, d = seg_matrix(S, l, sig, model)
        A, B, C, D = A * a + B * cc, A * b + B * d, C * a + D * cc, C * b + D * d
    S_end = PIECES[-1][2]
    ka = w / c * np.sqrt(S_end / np.pi)
    Zr = rho * c / S_end * (ka ** 2 / 2 + 1j * 0.85 * ka)            # flanged piston
    Zin = (A * Zr + B) / (C * Zr + D); H = 1 / (C * Zr + D)            # U_mouth / U_cone_back
    Ze = DRV['Re'] + 1j * w * DRV['Le']
    Zm = DRV['Rms'] + 1j * w * DRV['Mms'] + 1 / (1j * w * DRV['Cms']) + DRV['Sd'] ** 2 * Zin
    u = filt * DRV['Bl'] * V / Ze / (Zm + DRV['Bl'] ** 2 / Ze)
    Ud = DRV['Sd'] * u
    pref = 1j * w * rho / (2 * np.pi)                                  # half space, 1 m
    p_cone = pref * Ud
    p_mouth = -pref * Ud * H * np.exp(-1j * w / c * DELTA_MOUTH) / (1 + DELTA_MOUTH)
    dB = lambda p: 20 * np.log10(np.abs(p) / 20e-6 + 1e-30)
    Zel = Ze + DRV['Bl'] ** 2 / Zm
    v_mouth = np.abs(Ud * H) / S_end
    return dict(spl=dB(p_cone + p_mouth), cone=dB(p_cone), mouth=dB(p_mouth), Z=Zel, x=np.abs(u / (1j * w)),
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
def baffle_step(width_m):                    # first-order 6 dB step, -3 dB at 115/W (Olson; Linkwitz)
    fb = 115.0 / width_m / np.sqrt(2)
    x = 1j * f / fb
    return (1 + x) / (2 + x)

def band(y, lo, hi): m = (f >= lo) & (f <= hi); return y[m]
def at(y, fq): return float(np.interp(fq, f, y))

import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'analysis', 'acoustic_tl_v2')
os.makedirs(OUT, exist_ok=True)
FS = 48000.0
BS = 20 * np.log10(np.abs(baffle_step(0.42)))          # front about 0.42 m wide (waveguide Ø435, 417 mm wide)
# ---------- the first-test DSP presets (woofer channel = LF, tweeter channel = HF); free-standing, 0.5 m or more from any wall
# Preset 1. The tilt (stage 5) is SICA's network, and that network already takes out the baffle step: SICA's woofer rises
# only 3.7 dB from 100-300 Hz to 0.8-2 kHz in its test box, and that rise IS the box's step. So the low shelf adds only what
# this line and this front still lack (+2 dB; +6 with the tilt put the bass 3-5 dB above the midrange: review of 2026-12-10).
SHELF = 2.0
LF = [('high-pass Butterworth 24 dB/oct (two sections)', 'hp', 30.0, 0.0, 0.5412), ('', 'hp', 30.0, 0.0, 1.3066),
      ('bass peak', 'peq', 50.0, 3.0, 0.7), ('low shelf (what the line and the front still lack; free-standing)', 'ls', 220.0, SHELF, 0.9),
      ('SICA-equivalent tilt (the maker\'s 1.6 mH / 4.7 uF / 3.3 ohm network; it contains the baffle-step correction)', 'hs', 550.0, -8.0, 0.55),
      ('low-pass Linkwitz-Riley 24 dB/oct (two sections)', 'lp', 3000.0, 0.0, 0.7071), ('', 'lp', 3000.0, 0.0, 0.7071)]
HF = [('high-pass Linkwitz-Riley 24 dB/oct (two sections)', 'hp', 3000.0, 0.0, 0.7071), ('', 'hp', 3000.0, 0.0, 0.7071),
      ('top lift (the tweeter falls 5-6 dB from 4 to 10 kHz; SICA\'s network lifts it the same way)', 'hs', 9000.0, 5.0, 0.7)]
HF_LEVEL = -6.5                                        # SICA's network: -6.2 dB at 4-6 kHz, rising to -3 at 10 kHz and -1 at 15 kHz
OLD_SHELF, OLD_HF_LEVEL = 6.0, -5.5                    # the settings of 2026-12-08, kept only to show what the review changed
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

summary = dict(driver='SICA 6.5 C 1.5 CP 8+8 ohm (Z004102)', amplifier_v_rms_max=V_MAX, xmax_mm=XMAX * 1e3, cases={})
EQ = chain(LF)
BASS = LF[:4]                                          # high-pass, bass peak, low shelf
check = float(np.max(np.abs(20 * np.log10(np.abs(digital(LF)[f < 2500])) - 20 * np.log10(np.abs(EQ[f < 2500])))))
print('digital vs analog filters below 2.5 kHz: max difference %.2f dB' % check)
MIDBAND = 20 * np.log10(rho * DRV['Bl'] * 2.83 * DRV['Sd'] / (2 * np.pi * DRV['Re'] * DRV['Mms']) / 20e-6)
W_PUB = np.interp(np.log10(f), np.log10(SICA['woofer_spl'][0]), SICA['woofer_spl'][1])    # SICA's published woofer, no filter
A_PUB = np.clip(np.log10(f / 350.0) / np.log10(600.0 / 350.0), 0, 1)
M8 = (f >= 800) & (f <= 2000)
def whole(r):
    """The woofer without DSP on the whole f grid: this model (line, 0.42 m front) below 350 Hz, SICA's published curve
    above 600 Hz, cross-faded between. The model's level is set to the published level at 800-2000 Hz, where the
    baffle step is complete on SICA's box and on this front alike. No waveguide."""
    mod = r['spl'] + BS + (np.mean(W_PUB[M8]) - MIDBAND - np.mean(BS[M8]))
    return (1 - A_PUB) * mod + A_PUB * W_PUB
GAIN = 20 * np.log10(np.abs(EQ)); HEAD = float(GAIN.max())
for model in ('rigid', 'miki'):
    for fill in (0.0, 300.0, 600.0, 1000.0, 1500.0):
        kw = dict(R_dense=29000.0, fill=fill, model=model)
        r = simulate(**kw); rv = simulate(V=V_MAX, **kw)
        z = np.abs(r['Z']); ref = np.mean(band(r['spl'] + BS, 400, 700))
        case = dict(model=model, fill_pa_s_m2=fill,
                    z_peaks=[(round(float(f[i]), 1), round(float(z[i]), 1)) for i in range(1, len(f) - 1) if z[i] > z[i - 1] and z[i] > z[i + 1] and f[i] < 400],
                    z_dips=[(round(float(f[i]), 1), round(float(z[i]), 1)) for i in range(1, len(f) - 1) if z[i] < z[i - 1] and z[i] < z[i + 1] and f[i] < 1000],
                    z_max_140_170=round(float(band(z, 140, 170).max()), 1),
                    raw_free_standing_re_midband={q: round(at(r['spl'] + BS, q) - ref, 1) for q in (30, 35, 40, 45, 50, 60, 80, 100, 150, 200, 250, 300)},
                    spread_60_250_db_half_space=round(float(np.ptp(band(r['spl'], 60, 250))), 1))
        raw = whole(r); y = raw + GAIN; mid = np.mean(band(y, 600, 1200))
        flat = min((float(np.std(band(raw + 20 * np.log10(np.abs(chain(LF, sh))), 60, 1500))), float(sh)) for sh in np.arange(-4, 10.01, 0.5))
        old = raw + 20 * np.log10(np.abs(chain(LF, OLD_SHELF)))
        xf = rv['x'] * np.abs(EQ) * 10 ** (-HEAD / 20)
        lim = np.maximum(0, 20 * np.log10(np.maximum(xf, 1e-12) / XMAX))
        lvl = r['spl'] + BS + GAIN + 20 * np.log10(V_MAX / 2.83) - HEAD - lim
        case['preset'] = dict(headroom_db=round(HEAD, 1),
                              response_re_600_1200_hz={q: round(float(at(y, q) - mid), 1) for q in (30, 35, 40, 45, 50, 60, 80, 100, 150, 200, 300, 500, 800, 1000, 1500)},
                              flattest_low_shelf_db=flat[1],
                              bass_50_150_above_600_1200_db=round(float(np.mean(band(y, 50, 150)) - mid), 1),
                              same_with_the_old_plus_6_shelf_db=round(float(np.mean(band(old, 50, 150)) - np.mean(band(old, 600, 1200))), 1),
                              cone_travel_full_output_mm=round(float(band(xf, 10, 300).max() * 1e3), 2),
                              at_hz=round(float(f[(f >= 10) & (f <= 300)][band(xf, 10, 300).argmax()]), 1),
                              loudest_flat_45_300_db_1m=round(float(band(lvl, 45, 300).min()), 1),
                              mouth_air_speed_full_output_m_s=round(float(band(rv['v_mouth'] * np.abs(EQ) * 10 ** (-HEAD / 20), 15, 300).max()), 1))
        summary['cases']['%s_fill%d' % (model, fill)] = case
# group delay of cone + mouth (complex sum), rigid, fill 1000, preset
kw = dict(R_dense=29000.0, fill=1000.0, model='rigid')
# complex pressure of cone + mouth (simulate() returns levels only)
def pressure(E, **kw):
    A, B, C, D = np.ones_like(w, dtype=complex), np.zeros_like(w, dtype=complex), np.zeros_like(w, dtype=complex), np.ones_like(w, dtype=complex)
    done = False
    for sm, l, S in PIECES:
        if not done and sm > S_DENSE:
            A, B, C, D = A, A * kw['R_dense'] + B, C, C * kw['R_dense'] + D; done = True
        sig = kw['fill'] if S_DENSE < sm <= S_FILL_END else 0.0
        a, b, cc, d = seg_matrix(S, l, sig, kw['model']); A, B, C, D = A * a + B * cc, A * b + B * d, C * a + D * cc, C * b + D * d
    S_end = PIECES[-1][2]; ka = w / c * np.sqrt(S_end / np.pi); Zr = rho * c / S_end * (ka ** 2 / 2 + 1j * 0.85 * ka)
    Zin = (A * Zr + B) / (C * Zr + D); H = 1 / (C * Zr + D); Ze = DRV['Re'] + 1j * w * DRV['Le']
    Zm = DRV['Rms'] + 1j * w * DRV['Mms'] + 1 / (1j * w * DRV['Cms']) + DRV['Sd'] ** 2 * Zin
    u = E * DRV['Bl'] * 2.83 / Ze / (Zm + DRV['Bl'] ** 2 / Ze); Ud = DRV['Sd'] * u; pref = 1j * w * rho / (2 * np.pi)
    return pref * Ud * (1 - H * np.exp(-1j * w / c * DELTA_MOUTH) / (1 + DELTA_MOUTH))
pc = pressure(EQ, **kw); gd = -np.gradient(np.unwrap(np.angle(pc)), w) * 1e3
summary['group_delay_ms_rigid_fill1000_preset'] = {q: round(at(gd, q), 1) for q in (35, 40, 50, 60, 80, 100, 150, 200)}
# what the woofer channel presents to the amplifier
r = simulate(**kw); z = np.abs(r['Z'])
summary['woofer_impedance_ohm'] = {q: round(at(z, q), 1) for q in (20, 26, 30, 39, 50, 67, 100, 200, 500, 1000, 2000, 3000)}
summary['woofer_impedance_min'] = (round(float(f[(f > 100) & (f < 3000)][band(z, 100, 3000).argmin()]), 0), round(float(band(z, 100, 3000).min()), 2))
summary['midband_sensitivity_2_83V_1m_half_space_db'] = round(float(MIDBAND), 1)
# stuffing amounts
vol = lambda a, b: sum(l * S for sm, l, S in PIECES if a < sm <= b) * 1e3
V_CAGE = 3.1
zones = dict(bulb_around_and_behind_cage=vol(S_DENSE, 0.3214) - V_CAGE, rear_cap=vol(0.3214, 0.6167), run3_to_holders=vol(0.6167, S_FILL_END))
K2 = 1.736e-9                                          # Pelegrinis, Horoshenkov & Burnett (2015): sigma = K2 rho^2 / d^2
def g_per_l(sigma, denier): d = 10.13e-6 * np.sqrt(denier); return np.sqrt(sigma * d * d / K2)
summary['stuffing'] = dict(cage_sonorock_035_l=V_CAGE, cage_resistance_pa_s_m3=29000,
                           zones_l={k: round(v, 2) for k, v in zones.items()},
                           light_fill_g_per_l={'%d denier' % dn: {str(int(s_)): round(float(g_per_l(s_, dn)), 1) for s_ in (600, 1000, 1500)} for dn in (4, 6, 7, 15)},
                           light_fill_grams_6_denier={k: round(float(v * g_per_l(1000, 6))) for k, v in zones.items()})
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
for k in ('rigid_fill1000', 'miki_fill1000', 'rigid_fill0', 'rigid_fill600', 'rigid_fill1500', 'miki_fill600'):
    cs_ = summary['cases'][k]
    print(k, 'Zpk', cs_['z_peaks'][:4], 'Zdip', cs_['z_dips'][:3], 'Z140-170 max', cs_['z_max_140_170'], 'spread', cs_['spread_60_250_db_half_space'])
    print('   preset 1:', cs_['preset'])
print('DSP LF headroom', summary['dsp']['lf_headroom_db'])
for row in summary['dsp']['lf'] + summary['dsp']['hf']: print(row)


# ---------- charts 1-3: bass, cone travel, impedance (palette: reference slots 1-4, validated; every line also labelled)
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
yo = RAW_R + 20 * np.log10(np.abs(chain(LF, OLD_SHELF))); yo = yo - np.mean(band(yo, 600, 1200))
ax.plot(f, y0, color=GREY, lw=2, ls=(0, (4, 2)), label='line as built, no DSP')
ax.plot(f, yo, color=C4, lw=2, ls=(0, (6, 2, 1, 2)), label='settings of 8 Dec (low shelf +6 dB): bass too high')
ax.plot(f, y1, color=C1, lw=2, label='preset 1 (low shelf +2 dB)')
ax.plot(f, y2, color=C2, lw=2, ls=(0, (1, 1.5)), label='same, other stuffing model (Miki)')
axlog(ax, 20, 1500); ax.set_ylim(-24, 9); ax.axhline(0, color='#bbbbbb', lw=1)
label(ax, 70, at(y0, 70), 'no DSP', GREY); label(ax, 105, at(yo, 105) + 1.2, '8 Dec settings', C4); label(ax, 120, at(y1, 120) - 1.6, 'preset 1', C1)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('level relative to 600-1200 Hz (dB)')
ax.set_title('Woofer channel, free-standing (estimate; line model up to 350 Hz, SICA\'s curve from 600 Hz; no waveguide)', loc='left', fontsize=10, color=INK)
ax.legend(loc='lower right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a1_bass_response.png'), dpi=110); plt.close(fig)
# 2 cone travel at full output
fig, ax = plt.subplots(figsize=(9, 4.2))
xr = simulate(V=V_MAX, **kw)['x'] * np.abs(EQ) * 10 ** (-HEAD / 20) * 1e3
xm_ = simulate(V=V_MAX, **km)['x'] * np.abs(EQ) * 10 ** (-HEAD / 20) * 1e3
xn = simulate(V=V_MAX, filt=hp2(30), **kw)['x'] * 1e3
ax.plot(f, xn, color=GREY, lw=2, ls=(0, (4, 2)), label='full power, only a 30 Hz high-pass')
ax.plot(f, xr, color=C1, lw=2, label='full power with preset 1')
ax.plot(f, xm_, color=C2, lw=2, ls=(0, (1, 1.5)), label='same, Miki stuffing model')
ax.axhline(4.5, color=INK2, lw=1, ls='--'); ax.text(21, 4.62, 'Xmax 4.5 mm (SICA)', color=INK2, fontsize=9)
axlog(ax, 20, 500); ax.set_ylim(0, 6.5)
label(ax, 120, at(xr, 120), 'preset 1', C1)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('cone travel, peak (mm)')
ax.set_title('Cone travel at the loudest clean output (amplifier at 15.5 V rms on the most boosted note)', loc='left', fontsize=11, color=INK)
ax.legend(loc='upper right', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a2_cone_travel.png'), dpi=110); plt.close(fig)
# 3 impedance: what the measurement should show, empty line vs filled
fig, ax = plt.subplots(figsize=(9, 4.4))
for fill, col, ls, nm in ((0.0, GREY, (0, (4, 2)), 'cage only, rest of the line empty'), (600.0, C4, (0, (6, 2, 1, 2)), 'light fill 600 Pa·s/m²'),
                           (1000.0, C1, '-', 'light fill 1000 Pa·s/m² (target)'), (1500.0, C3, (0, (1, 1.5)), 'light fill 1500 Pa·s/m²')):
    zz = np.abs(simulate(R_dense=29000.0, fill=fill, model='rigid')['Z'])
    ax.plot(f, zz, color=col, lw=2, ls=ls, label=nm)
ax.axhline(DRV['Re'], color=INK2, lw=1, ls='--'); ax.text(21, DRV['Re'] + 0.4, 'Re 5.1 Ω', color=INK2, fontsize=9)
axlog(ax, 15, 1000); ax.set_ylim(0, 40)
label(ax, 165, 33, 'empty line: sharp peak near 155 Hz', GREY)
z1 = np.abs(simulate(R_dense=29000.0, fill=1000.0)['Z']); label(ax, 67, at(z1, 67), 'target', C1)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('woofer impedance |Z| (Ω)')
ax.set_title('Woofer impedance in the line: what a measurement should show', loc='left', fontsize=11, color=INK)
ax.legend(loc='upper left', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a3_impedance.png'), dpi=110); plt.close(fig)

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
COPY_W, COPY_T, COPY_T_LEVEL = copy_w(rnd(pw)), copy_t(rnd(pt[:6])), round(float(pt[6]), 1)
P1 = (chain(LF), chain(HF) * 10 ** (HF_LEVEL / 20))
P2 = (chain(BASS + COPY_W), chain(COPY_T) * 10 ** (COPY_T_LEVEL / 20))
P_OLD = (chain(LF, OLD_SHELF), chain(HF[:2]) * 10 ** (OLD_HF_LEVEL / 20))
# the woofer without DSP on this grid: level from whole() below 2.5 kHz and from the published curve above; phase from the published curve
WX = 10 ** (np.where(f <= 2500, np.interp(f, f_main, RAW_R), dBx(W_pub)) / 20) * np.exp(1j * np.angle(W_pub))
QX = (40, 50, 60, 80, 100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 8000, 10000, 12000, 15000)
def system(preset, T=None, dsp_delay=0.0):
    """Sum of both channels in front of the speaker, relative to its own 600-1200 Hz level. dsp_delay: tweeter delay set in the DSP."""
    Wc = WX * preset[0]; Tc = (T_pub if T is None else T) * preset[1] * CAP47 * OFF_POL * np.exp(-jwx * (OFF_D + dsp_delay)); S = dBx(Wc + Tc)
    mid = float(np.mean(S[(f >= 600) & (f <= 1200)]))
    i = np.argmin(np.abs(dBx(Wc) - dBx(Tc)) + 1e3 * ((f < 1200) | (f > 5000)))
    return dict(level_600_1200_hz_db_2_83v=round(mid, 1), response_re_600_1200_hz={q: round(atx(S, q) - mid, 1) for q in QX},
                woofer_equals_tweeter_at_hz=int(round(float(f[i]), -1)), each_below_the_sum_db=round(float(S[i] - dBx(Wc)[i]), 1),
                phase_apart_deg=int(round(float(np.degrees(np.angle((Tc / Wc)[i])))))), S - mid
sica_mid = float(np.mean(SUM_pub[(f >= 600) & (f <= 1200)]))
summary['whole_range'] = dict(
    note='Estimate on SICA\'s published curves; the woofer below 350 Hz from the line model (rigid, fill 1000). The waveguide is NOT included. '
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
    settings_of_2026_12_08=system(P_OLD)[0],
    preset_1=system(P1)[0], preset_1_other_tweeter_estimate=system(P1, T=T_alt)[0],
    preset_1_tweeter_delay_minus_0_05_ms=system(P1, dsp_delay=-0.05e-3)[0], preset_1_tweeter_delay_plus_0_05_ms=system(P1, dsp_delay=0.05e-3)[0],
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
print('\nwhole range (no waveguide):')
for k in ('sica_published_woofer_rise_db', 'acoustic_offset_from_sica_sum', 'sica_published_minus_computed_db', 'tweeter_drive_db_at_1000_1500_2000_hz'): print('  ', k, wr[k])
for k in ('settings_of_2026_12_08', 'preset_1', 'preset_1_other_tweeter_estimate', 'preset_1_tweeter_delay_minus_0_05_ms', 'preset_1_tweeter_delay_plus_0_05_ms', 'preset_2', 'preset_2_other_tweeter_estimate'):
    v = wr[k]; print('  %-38s' % k, ' '.join('%5.1f' % v['response_re_600_1200_hz'][q] for q in QX), '| equal at', v['woofer_equals_tweeter_at_hz'], 'Hz,', v['phase_apart_deg'], 'deg apart')
print('  %-38s' % 'sica published (its own box)', ' ' * 12 + ' '.join('%5.1f' % wr['sica_published_system_re_600_1200_hz'][q] for q in QX if q >= 60))
print('preset 2 fit:', summary['dsp_preset_2_sica_copy']['fit_to_sica_network'], 'tweeter level', COPY_T_LEVEL, '| digital vs analog:', summary['digital_vs_analog_1_to_16_khz_max_db'])
for row in summary['dsp_preset_2_sica_copy']['lf'][4:] + summary['dsp_preset_2_sica_copy']['hf']: print('  ', row['stage'], row['type'], row['f_hz'], row['gain_db'], row['q'])
# 4 filters: both presets against SICA's passive network (electrical)
fig, ax = plt.subplots(figsize=(9, 4.6)); sel = (f >= 20) & (f <= 20000); seln = (f >= 100) & (f <= 20000)
ax.plot(f[sel], dBx(P1[0])[sel], color=C1, lw=2, label='woofer channel, preset 1')
ax.plot(f[sel], dBx(P1[1])[sel], color=C2, lw=2, label='tweeter channel, preset 1')
ax.plot(f[sel], dBx(P2[0])[sel], color=C1, lw=1.6, ls=(0, (5, 2)), label='woofer channel, preset 2 (copy of SICA\'s network)')
ax.plot(f[sel], dBx(P2[1])[sel], color=C2, lw=1.6, ls=(0, (5, 2)), label='tweeter channel, preset 2 (copy of SICA\'s network)')
ax.plot(f[seln], dBx(NET_W)[seln], color=INK2, lw=1.2, ls=(0, (1, 1.5)), label='SICA passive network itself (schematic, published impedances)')
ax.plot(f[seln], dBx(NET_T)[seln], color=INK2, lw=1.2, ls=(0, (1, 1.5)))
axlog(ax, 20, 20000); ax.set_ylim(-30, 8)
label(ax, 62, atx(dBx(P1[0]), 62), 'woofer', C1); label(ax, 11000, atx(dBx(P1[1]), 11000) - 2.0, 'tweeter', C2)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('filter gain (dB), before the common headroom cut')
ax.set_title('First-test DSP filters (voltage at the drivers) and the maker\'s passive crossover', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower center', frameon=False, fontsize=8.5); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a4_dsp_filters.png'), dpi=110); plt.close(fig)
# 5 the whole range: what each setting should give in front of the speaker
fig, ax = plt.subplots(figsize=(9, 4.8)); sel = (f >= 30) & (f <= 20000)
ax.plot(f[sel], system(P_OLD)[1][sel], color=GREY, lw=2, ls=(0, (4, 2)), label='settings of 8 Dec (superseded)')
ax.plot(f[sel], system(P1)[1][sel], color=C1, lw=2, label='preset 1 (3 kHz filters, corrected levels)')
ax.plot(f[sel], system(P2)[1][sel], color=C3, lw=2, ls=(0, (6, 2, 1, 2)), label='preset 2 (copy of SICA\'s network)')
ax.plot(f[(f >= 60) & (f <= 19000)], (SUM_pub - sica_mid)[(f >= 60) & (f <= 19000)], color=INK2, lw=1.2, ls=(0, (1, 1.5)), label='SICA\'s own network in SICA\'s box (published)')
axlog(ax, 30, 20000); ax.set_ylim(-12, 9); ax.axhline(0, color='#bbbbbb', lw=1)
label(ax, 75, system(P_OLD)[1][np.searchsorted(f, 75)] + 1.3, '8 Dec settings', GREY); label(ax, 6800, system(P1)[1][np.searchsorted(f, 6800)] + 1.6, 'preset 1', C1)
label(ax, 95, system(P2)[1][np.searchsorted(f, 95)] - 1.6, 'preset 2', C3)
ax.set_xlabel('frequency (Hz)'); ax.set_ylabel('level relative to 600-1200 Hz (dB)')
ax.set_title('Whole range, free-standing (estimate on SICA\'s published curves; waveguide not included)', loc='left', fontsize=11, color=INK)
ax.legend(loc='lower center', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'a5_whole_range.png'), dpi=110); plt.close(fig)
f = f_main
print('charts written to', OUT)
