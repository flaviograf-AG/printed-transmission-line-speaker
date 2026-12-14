"""Bulb (coupling chamber) with a nested stuffed zone + tapered line. Rough 1-D estimate.
Elements: ('duct',S,l,R) or ('shunt',V,Rs)  -> lossy side volume: Z = Rs + 1/(jwC), C = V/(rho c^2)."""
import numpy as np
from tl_model import rho, c, DRV
def chain(f, els):
    w = 2*np.pi*f
    A = np.ones_like(f, dtype=complex); B = np.zeros_like(A); C = np.zeros_like(A); D = np.ones_like(A)
    for e in els:
        if e[0] == 'duct':
            _, S, l, R = e
            g = np.sqrt(1 - 1j*R/(w*rho)); k = w/c*g; Zc = rho*c/S*g
            a, b, cc, d = np.cos(k*l), 1j*Zc*np.sin(k*l), 1j*np.sin(k*l)/Zc, np.cos(k*l)
        else:
            _, V, Rs = e
            Y = 1/(Rs + 1/(1j*w*V/(rho*c*c)))
            a, b, cc, d = 1, 0, Y, 1
        A, B, C, D = A*a + B*cc, A*b + B*d, C*a + D*cc, C*b + D*d
    return A, B, C, D
def sim(f, els, S_end, V=2.83, drv=DRV, filt=None):
    w = 2*np.pi*f
    A, B, C, D = chain(f, els)
    ka = w/c*np.sqrt(S_end/np.pi)
    Zr = rho*c/S_end*((ka**2)/2 + 1j*0.85*ka)
    Zin = (A*Zr + B)/(C*Zr + D); H = 1/(C*Zr + D)
    Ze = drv['Re'] + 1j*w*drv['Le']
    Zm = drv['Rms'] + 1j*w*drv['Mms'] + 1/(1j*w*drv['Cms']) + drv['Sd']**2*Zin
    g = filt if filt is not None else 1.0
    u = g*drv['Bl']*V/Ze/(Zm + drv['Bl']**2/Ze)
    Ud = drv['Sd']*u; pref = 1j*w*rho/(2*np.pi)
    # V in volts rms; x = travel each way, peak, as Xmax (until 2026-12-15 it was the rms travel)
    return dict(spl=20*np.log10(np.abs(pref*Ud*(1-H))/20e-6), x=np.sqrt(2)*np.abs(u/(1j*w)), z=np.abs(Ze + drv['Bl']**2/Zm))
BULB = np.array([240,258,323,429,564,694,778,795,768,713,638,551,465,387,324,277,249])*1e-4
DL = 0.315/len(BULB)
def bulb_full(R):                      # whole cross-section stuffed
    return [('duct', S, DL, R) for S in BULB]
def bulb_lined(R, S_core=240e-4, R_core=0.0):   # clear core, stuffed ring between inner shape and bulb wall
    els = []; rc = np.sqrt(S_core/np.pi)
    for S in BULB:
        els.append(('duct', min(S, S_core), DL, R_core))
        if S > S_core*1.02:
            t = np.sqrt(S/np.pi) - rc
            els.append(('shunt', (S - S_core)*DL, R*(t/3)/(2*np.pi*rc*DL)))
    return els
def bulb_plug(R, frac=0.5, R_ann=0.0):  # stuffed central body (frac of local area), clear ring around it
    els = []
    for S in BULB:
        Sp = frac*max(S - 240e-4, 0)/ (1-0) if False else frac*S
        Sp = min(Sp, S - 180e-4) if S > 260e-4 else 0.0     # keep >=180 cm2 clear
        Sp = max(Sp, 0.0)
        els.append(('duct', S - Sp, DL, R_ann))
        if Sp > 0:
            rp = np.sqrt(Sp/np.pi)
            els.append(('shunt', Sp*DL, R*(rp/4)/(2*np.pi*rp*DL)))
    return els
def taper(S0, SL, L, R0, xe, n=60):
    d0, d1 = np.sqrt(S0), np.sqrt(SL)
    return [('duct', (d0 + (d1-d0)*(i+0.5)/n)**2, L/n, R0*max(0.0, 1-((i+0.5)/n)/xe)) for i in range(n)]
def vol(els): return sum(e[1]*e[2] if e[0]=='duct' else e[1] for e in els)*1e3
def hp(f, fc):
    s = 1j*f/fc; return s**2/(s**2 + np.sqrt(2)*s + 1)
