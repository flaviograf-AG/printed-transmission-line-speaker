"""Read SICA's published curves for the 6.5 C 1.5 CP (Z004102) straight out of the data sheet PDF.

The plots in SICA's 2023 sheet are vector graphics, so the curves are read as numbers (no tracing by eye):
page 1  woofer and tweeter response without filter (18 L vented test box, 1 W, 1 m) and both impedance curves;
page 3  SICA's passive crossover ZC04102 in a 17 L box: filtered woofer, filtered tweeter and their sum.

Run:  python analysis/sica_trace.py [path to Z004102_2023.pdf]
Writes analysis/sica_z004102/: curves.json (used by tl_v2_acoustic.py) and four stand-in driver files
(*_traced.frd, *_traced.zma) for VituixCAD until SICA sends real ones. Their phase is CALCULATED, not measured:
minimum phase for the responses (cepstrum method, as VituixCAD and REW do for traced curves), a fitted lumped
model for the impedances.

The PDF itself is not tracked (SICA's copyright); curves.json is, so the estimate runs from a clean checkout.
Prior art checked: VituixCAD "SPL Trace" and WebPlotDigitizer (the usual tools; both trace a picture by hand,
not needed here because the PDF holds the paths); PyMuPDF `Page.get_drawings()` used to read them.
Needs: pymupdf, numpy, scipy (least-squares fit of the impedance model)."""
import json, os, sys
import numpy as np
import pymupdf

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, 'Z004102_2023.pdf')
OUT = os.path.join(REPO, 'analysis', 'sica_z004102')
GRID_HZ = [20, 30, 40, 50, 60, 70, 80, 90, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000,
           2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000, 20000]


def plot(page, box):
    """Grid lines and curves of the plot inside box (x0, y0, x1, y1)."""
    xs, ys, curves = set(), set(), []
    for d in page.get_drawings():
        lines = [it for it in d['items'] if it[0] == 'l']
        if not lines or not (box[0] <= lines[0][1].x <= box[2] and box[1] <= lines[0][1].y <= box[3]):
            continue
        if len(lines) >= 40 and d['rect'].width > 60:                       # a curve (the small logo has 48 short lines)
            pts = [(lines[0][1].x, lines[0][1].y)] + [(it[2].x, it[2].y) for it in lines]
            curves.append(dict(xy=np.array(pts), width=d['width'], orange=d['color'][0] > 0.5 and d['color'][2] < 0.4))
            continue
        for it in lines:
            p, q = it[1], it[2]
            if abs(p.x - q.x) < 0.05 and abs(p.y - q.y) > 30: xs.add(round(p.x, 1))
            if abs(p.y - q.y) < 0.05 and abs(p.x - q.x) > 60: ys.add(round(p.y, 1))
    xs, ys = sorted(xs), sorted(ys)
    xs = [x for i, x in enumerate(xs) if i == 0 or x - xs[i - 1] > 0.5]     # the right frame is drawn twice
    if len(xs) != len(GRID_HZ) or len(ys) != 61:
        raise SystemExit('unexpected grid: %d vertical, %d horizontal lines (expected %d and 61)' % (len(xs), len(ys), len(GRID_HZ)))
    return xs, ys, curves


def read(page, box):
    xs, ys, curves = plot(page, box)
    y60, y120 = ys[-1], ys[0]                                               # 60 dB at the bottom, 120 dB at the top, 1 dB per line
    out = []
    for c in curves:
        fq = 10 ** np.interp(c['xy'][:, 0], xs, np.log10(GRID_HZ))
        db = 60 + (y60 - c['xy'][:, 1]) * 60.0 / (y60 - y120)
        # the impedance axis shares the frame: logarithmic, 500 ohm at the top, 10 ohm 82.4/111.94 of the way down
        ohm = 500.0 * 10 ** (-(c['xy'][:, 1] - y120) / (y60 - y120) * 111.94 / 48.5)
        o = np.argsort(fq)
        out.append(dict(c, f=fq[o], db=db[o], ohm=ohm[o]))
    return out


doc = pymupdf.open(PDF)
p1 = read(doc[0], (320, 410, 565, 535))
p3 = read(doc[2], (135, 600, 445, 760))
pick = lambda cs, orange, thick: [c for c in cs if c['orange'] == orange and (c['width'] > 1.0) == thick]
C = {'woofer_spl': pick(p1, False, True)[0], 'tweeter_spl': pick(p1, False, False)[0],
     'woofer_z': pick(p1, True, True)[0], 'tweeter_z': pick(p1, True, False)[0]}
thin3 = sorted(pick(p3, False, False), key=lambda c: c['f'][0])            # the filtered woofer starts at the left edge
C.update({'sys_sum': pick(p3, False, True)[0], 'sys_woofer': thin3[0], 'sys_tweeter': thin3[1]})
curves = {k: [list(map(float, v['f'])), list(map(float, v['ohm' if k.endswith('_z') else 'db']))] for k, v in C.items()}
os.makedirs(OUT, exist_ok=True)
json.dump(dict(source='SICA data sheet Z004102, pages dated 14/12/23 (driver) and 27/06/2023 (crossover ZC04102)',
               units='Hz; dB SPL at 1 W, 1 m for *_spl and sys_*; ohm for *_z. Values of 60.0 dB are the plot floor, not data.',
               curves=curves), open(os.path.join(OUT, 'curves.json'), 'w'), indent=0)

# ---------- checks against the sheet's own table, and the stand-in driver files
fw, zw = map(np.array, curves['woofer_z']); ft, zt = map(np.array, curves['tweeter_z'])
print('woofer impedance peak %.1f ohm at %.1f Hz (sheet: fs 50.8 Hz); lowest above it %.2f ohm (sheet: Re 5.1)' % (zw.max(), fw[zw.argmax()], zw[fw > 80].min()))
m = (ft > 800) & (ft < 3000)
print('tweeter impedance peak %.1f ohm at %.0f Hz (sheet: fs 1500 Hz); lowest %.2f ohm (sheet: Re 6.0)' % (zt[m].max(), ft[m][zt[m].argmax()], zt.min()))
for k in ('woofer_spl', 'tweeter_spl', 'sys_sum'):
    fq, v = map(np.array, curves[k])
    print('%-12s' % k, ' '.join('%d: %.1f' % (q, np.interp(np.log10(q), np.log10(fq), v)) for q in (100, 300, 1000, 2000, 3000, 5000, 10000, 15000) if fq[0] <= q <= fq[-1]))

from scipy.optimize import least_squares
FSX, NX = 192000.0, 1 << 17
fl = np.arange(NX // 2 + 1) * FSX / NX


def minphase(name, lo_slope, hi_slope):
    """Complex response on fl: published magnitude, tails continued at fixed dB/octave, minimum phase."""
    fq, v = map(np.array, curves[name]); keep = v > 60.6; fq, v = fq[keep], v[keep]
    db = np.interp(np.log10(np.maximum(fl, 1e-3)), np.log10(fq), v)
    lo, hi = fl < fq[0], fl > fq[-1]
    db[lo] = v[0] + lo_slope * np.log2(np.maximum(fl[lo], 0.5) / fq[0]); db[hi] = v[-1] - hi_slope * np.log2(fl[hi] / fq[-1])
    ln = db / 20 * np.log(10)
    cep = np.fft.ifft(np.concatenate((ln, ln[-2:0:-1]))).real
    w = np.zeros(NX); w[0] = 1; w[1:NX // 2] = 2; w[NX // 2] = 1
    return np.exp(np.fft.fft(cep * w))[:NX // 2 + 1]


def zmodel(p, fq):
    Re, Res, Q, fs, K, n = p
    return Re + Res / (1 + 1j * Q * (fq / fs - fs / fq)) + K * (2j * np.pi * fq) ** n


def zfit(fq, z, re0, fs0):
    r = least_squares(lambda p: np.log(np.abs(zmodel(p, fq))) - np.log(z), [re0, 10, 3, fs0, 0.01, 0.7],
                      bounds=([3, 0.1, 0.2, fs0 * 0.7, 1e-6, 0.3], [9, 100, 20, fs0 * 1.3, 1, 1.0]))
    return r.x, 100 * float(np.sqrt(np.mean(r.fun ** 2)))


fo = np.logspace(np.log10(20), np.log10(20000), 400)
NOTE = 'traced from the vector curves of SICA data sheet Z004102 (2023). Phase is CALCULATED, not measured.'
for name, key, lo, hi, slopes, what in (('woofer', 'woofer_spl', 30, 19500, (24, 24), 'woofer, SICA 18 L vented test box, 1 W, 1 m, no filter'),
                                        ('tweeter', 'tweeter_spl', 700, 19500, (12, 12), 'tweeter, same box, 1 W, 1 m, no filter')):
    H = minphase(key, *slopes); sel = (fo >= lo) & (fo <= hi)
    mag = np.interp(fo[sel], fl, 20 * np.log10(np.abs(H))); ph = np.degrees(np.interp(fo[sel], fl, np.unwrap(np.angle(H))))
    with open(os.path.join(OUT, 'Z004102_%s_traced.frd' % name), 'w') as fh:
        fh.write('* %s\n* %s Minimum phase from the magnitude.\n* Hz  dB  deg\n' % (what, NOTE))
        for a, b, c in zip(fo[sel], mag, (ph + 180) % 360 - 180): fh.write('%.2f\t%.2f\t%.1f\n' % (a, b, c))
for name, fq, z, re0, fs0, what in (('woofer', fw, zw, 5.5, 50.8, 'woofer, free air'), ('tweeter', ft, zt, 6.5, 1500.0, 'tweeter')):
    p, err = zfit(fq, z, re0, fs0); sel = (fo >= fq.min()) & (fo <= fq.max())
    print('%s impedance model: Re %.2f ohm, resonance %.0f Hz, fit within %.1f%% rms' % (name, p[0], p[3], err))
    with open(os.path.join(OUT, 'Z004102_%s_traced.zma' % name), 'w') as fh:
        fh.write('* %s\n* %s Phase from a fitted lumped model.\n* Hz  ohm  deg\n' % (what, NOTE))
        for a, b, c in zip(fo[sel], np.interp(np.log10(fo[sel]), np.log10(fq), z), np.degrees(np.angle(zmodel(p, fo[sel])))): fh.write('%.2f\t%.3f\t%.1f\n' % (a, b, c))
print('written to', OUT)
