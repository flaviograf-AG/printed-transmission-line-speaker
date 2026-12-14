"""Rough 1-D plane-wave transmission-line model (textbook transfer-matrix cascade,
the same class of model Hornresp uses). ESTIMATE ONLY. The built line was compared with Hornresp: check_hornresp.py.
Stuffing = rigid-frame flow-resistivity model: rho_eff = rho0*(1 - j*R/(w*rho0)).

Why home-made (2026-11-24): Hornresp is the standard tool but has no scripting, so it could
not be run for sweeps here; pyfar and scimpy have no line-plus-driver model; the Augspurger
2000 and Martin King alignment tables were searched but their values were not retrievable.
Checked against two known cases: sealed 10 L box (81.4 Hz vs 81.8 expected) and an empty
open 1.93 m pipe (42.7 Hz vs 43). See ../docs/calculations.md.
Run the scripts in this folder with plain `python` (they import each other).
"""
import numpy as np, json, sys

rho, c = 1.20, 344.0

# SICA 6.5 C 1.5 CP (Z004102) datasheet
DRV = dict(Re=5.1, Le=0.44e-3, Bl=7.21, Mms=13.1e-3, Cms=745e-6, Qms=6.09, Sd=122.7e-4, fs=50.8, xmax=4.5e-3)
DRV['Rms'] = 2*np.pi*DRV['fs']*DRV['Mms']/DRV['Qms']

def segs_from_profile(areas_cm2, total_len, R_of_x, n_sub=1):
    """areas at equally spaced stations along the line (driver -> terminus)."""
    a = np.asarray(areas_cm2, float)*1e-4
    n = len(a)
    dl = total_len/n
    return [(a[i], dl, R_of_x((i+0.5)/n)) for i in range(n)]

def line_matrix(f, segs):
    w = 2*np.pi*f
    A = np.ones_like(f, dtype=complex); B = np.zeros_like(A); C = np.zeros_like(A); D = np.ones_like(A)
    for S, l, R in segs:
        g = np.sqrt(1 - 1j*R/(w*rho))
        k = w/c*g
        Zc = rho*c/S*g
        a, b, cc, d = np.cos(k*l), 1j*Zc*np.sin(k*l), 1j*np.sin(k*l)/Zc, np.cos(k*l)
        A, B, C, D = A*a + B*cc, A*b + B*d, C*a + D*cc, C*b + D*d
    return A, B, C, D

def simulate(f, segs, S_end, V=2.83, closed=False, drv=DRV):
    w = 2*np.pi*f
    A, B, C, D = line_matrix(f, segs)
    a_end = np.sqrt(S_end/np.pi)
    ka = w/c*a_end
    Zr = rho*c/S_end*((ka**2)/2 + 1j*0.85*ka)          # flanged piston, low ka
    if closed:
        Zin = A/C; H = np.zeros_like(A)
    else:
        Zin = (A*Zr + B)/(C*Zr + D)
        H = 1/(C*Zr + D)                                # U_end / U_in
    Ze = drv['Re'] + 1j*w*drv['Le']
    Zm = drv['Rms'] + 1j*w*drv['Mms'] + 1/(1j*w*drv['Cms']) + drv['Sd']**2*Zin
    u = drv['Bl']*V/Ze/(Zm + drv['Bl']**2/Ze)
    Ud = drv['Sd']*u
    Zel = Ze + drv['Bl']**2/Zm
    pref = 1j*w*rho/(2*np.pi*1.0)                       # half space, 1 m
    p_d = pref*Ud; p_t = -pref*Ud*H
    spl = lambda p: 20*np.log10(np.abs(p)/np.sqrt(2)/20e-6 + 1e-12) if False else 20*np.log10(np.abs(p)/20e-6 + 1e-12)
    return dict(spl=spl(p_d + p_t), spl_d=spl(p_d), spl_t=spl(p_t), z=np.abs(Zel), x=np.sqrt(2)*np.abs(u/(1j*w)), H=H)      # V in volts rms; x = travel each way, peak, as Xmax

def volume_l(segs):
    return sum(S*l for S, l, R in segs)*1e3

def summary(name, f, r, segs, V_hi=15.5):
    ref = np.mean(r['spl'][(f > 150) & (f < 300)])
    def fx(drop):
        idx = np.where((f < 150) & (r['spl'] < ref - drop))[0]
        return f[idx[-1]] if len(idx) else float('nan')
    band = (f > 60) & (f < 400)
    ripple = r['spl'][band].max() - r['spl'][band].min()
    # impedance peaks
    z = r['z']; pk = [(round(float(f[i]), 1), round(float(z[i]), 1)) for i in range(1, len(f)-1) if z[i] > z[i-1] and z[i] > z[i+1] and f[i] < 400]
    xm = r['x']*V_hi/2.83*1e3
    over = f[(xm > 4.5) & (f > 20)]
    print(f"{name:34s} L={sum(s[1] for s in segs):.2f}m V={volume_l(segs):5.1f}L ref={ref:5.1f}dB f3={fx(3):5.1f} f6={fx(6):5.1f} f10={fx(10):5.1f} ripple60-400={ripple:4.1f}dB  x>xmax@{V_hi}V up to {over.max() if len(over) else 0:4.1f}Hz  Zpeaks={pk[:4]}")
    return ref

if __name__ == '__main__':
    pass
