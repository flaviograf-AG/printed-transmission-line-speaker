"""Taper requirement sweeps for: bulb (as measured) + dense zone behind driver + tapered line.
Rough 1-D estimate (see tl_model.py / tl_bulb.py). All cases: 30 W (15.5 V), 30 Hz 2nd-order high-pass."""
import numpy as np
from tl_bulb import *
f = np.logspace(np.log10(15), np.log10(1000), 700); HP = hp(f, 30)
LB = 0.315                                  # bulb length along the path
def dense_bulb(Rac=15000., Rb=1000., n=4):
    """first n bulb stations carry the dense zone; Rac = total acoustic resistance, Pa.s/m3"""
    k = Rac/sum(DL/S for S in BULB[:n])     # flow resistivity giving that Rac
    return [('duct', S, DL, k if i < n else Rb) for i, S in enumerate(BULB)]
def line(L, d_end, law='cone', R0=1000., xe=0.5, n=60, d0=0.1748, hold=0.0, steps=None):
    Lt = L - LB; els = []
    for i in range(n):
        x = (i+0.5)/n
        if steps is not None:                # stepped: list of (fraction_end, diameter)
            d = [dd for fe, dd in steps if x <= fe][0]
        else:
            xx = 0.0 if x < hold else (x-hold)/(1-hold)
            if law == 'cone':  d = d0 + (d_end-d0)*xx
            elif law == 'area': d = np.sqrt(d0**2 + (d_end**2-d0**2)*xx)
            elif law == 'expo': d = d0*(d_end/d0)**xx
        els.append(('duct', np.pi*d*d/4, Lt/n, R0*max(0.0, 1-x/xe)))
    return els
def metrics(els, S_end, V=15.5):
    r = sim(f, els, S_end, filt=HP); x = r['x']*V/2.83*1e3; s = r['spl']
    m = (f >= 30) & (f <= 120); b = (f > 60) & (f < 250)
    # mouth air speed at 30 W, peak: |U_end|/S_end
    w = 2*np.pi*f; A, B, C, D = chain(f, els); ka = w/c*np.sqrt(S_end/np.pi)
    Zr = rho*c/S_end*((ka**2)/2 + 1j*0.85*ka); H = 1/(C*Zr + D)
    Ud = DRV['Sd']*r['x']*w*V/2.83
    v = np.abs(Ud*H)/S_end
    return dict(xpk=x[m].max(), fx=f[m][x[m].argmax()], spread=s[b].max()-s[b].min(),
                s40=np.interp(40, f, s), s50=np.interp(50, f, s), s60=np.interp(60, f, s), s100=np.interp(100, f, s),
                vmouth=v[(f > 25) & (f < 200)].max(), vol=vol(els))
def case(L, d_end, law='cone', R0=1000., xe=0.5, Rac=15000., Rb=1000., **kw):
    els = dense_bulb(Rac, Rb) + line(L, d_end, law, R0, xe, **kw)
    return metrics(els, np.pi*d_end**2/4)

if __name__ == '__main__':
    # Re-run after the build with as-built numbers: edit L (m), end diameter (m), hold (fraction of the
    # post-bulb length kept at the starting diameter) and Rac (dense zone, Pa.s/m3).
    A = lambda d: np.pi*d*d/4
    layouts = {'A bulb concentric  L=1.55': dict(L=1.55, hold=0.334),
               'B bulb shifted up  L=1.50': dict(L=1.50, hold=0.279)}
    fills = {'fill 1000 first 50%': dict(R0=1000, xe=0.5), 'fill 1000 first 70%': dict(R0=1000, xe=0.7),
             'fill 500 first 50%': dict(R0=500, xe=0.5), 'fill 2000 first 30%': dict(R0=2000, xe=0.3),
             'fill 2000 first 50%': dict(R0=2000, xe=0.5)}
    for name, k in layouts.items():
        for Rac in (15000., 20000.):
            for fn, fk in fills.items():
                m = metrics(dense_bulb(Rac) + line(k['L'], 0.100, 'cone', hold=k['hold'], **fk), A(0.100))
                print(f"{name} | dense {Rac/1000:.0f}k | {fn:20s} | travel {m['xpk']:.2f} mm | spread 60-250 Hz {m['spread']:.1f} dB"
                      f" | level 40/50/60 Hz {m['s40']:.1f}/{m['s50']:.1f}/{m['s60']:.1f} dB | mouth {m['vmouth']:.1f} m/s | {m['vol']:.1f} L")
