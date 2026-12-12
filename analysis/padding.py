"""padding.py - how much absorbing material goes where, how to cut it, and which thread goes through which eye.

Run after analysis/section_outline.py, with ordinary Python (numpy, matplotlib):
  python analysis/padding.py
Reads tl_v2_report.json and analysis/padding/section.json; writes analysis/padding/padding.json and three drawings.

The grams per litre come from Pelegrinis et al. 2015 (flow resistivity of polyester fibre from density and fibre
diameter); everything else here is the volume of plain solids and distances between points of the model. The cut
pattern has not been tried on a real speaker.

Prior art checked: nothing to reuse for this shape; numpy and matplotlib do the work.
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'padding')
REP = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))
SEC = json.load(open(os.path.join(OUT, 'section.json')))
P = REP['params']; Z3, Z4, ZMID = P['Z3'], P['Z4'], P['ZMID']
RB = 87.5                                            # pipe radius in the cap and run 3
BY, BW = np.array(SEC['bulb'])[:, 0], np.array(SEC['bulb'])[:, 1:]          # bulb: inner radius in 15 directions
mean_r = lambda cols: (lambda y: np.interp(y, BY, np.sqrt((BW[:, cols] ** 2).mean(axis=1))))
bulb = mean_r(range(15))                             # mean inner radius
bulb_top, bulb_bottom = mean_r([5, 6]), mean_r([13])  # straight up (168 and 192 deg), straight down (0 deg)
POCKETS = {'bottom': (12, 13, 14), 'lower sides (2)': (0, 1, 2, 9, 10, 11), 'upper sides (2)': (3, 4, 5, 6, 7, 8)}  # between the ribs
GPL = 18.8                                           # g per litre for 1 000 Pa s/m2 with 6 denier polyester
ORANGE, BLUE, GREY, RED, GREEN = '#d9822b', '#9cc3e6', '#5b6168', '#c0392b', '#2e7d4f'

# ---- dense wool. Driver (SICA drawing): flange front at Y -122.6, basket 45.0 deep, then the magnet, 34 long, dia 102.
Y_FLANGE = -122.6; Y_MAG0, Y_MAG1, R_MAG = Y_FLANGE + 45.0, Y_FLANGE + 79.0, 51.0
Y_SEAT, R_OPEN = Y_FLANGE + 6.5, 72.0
Y_BASE, Y_TIP = -38.0, 67.0                          # inner face of the cage: widest end and point
R_BASE = float(bulb(Y_BASE))
cone = lambda y: 2.0 + (R_BASE - 2.0) * (Y_TIP - y) / (Y_TIP - Y_BASE)
Y_COLLAR = -73.0; R_IN = 54.0                        # collar round the magnet: 4.6 behind the basket, 3 clear of the magnet
T_SLAB = 60.0; HOLLOW_D, HOLLOW_T = 40.0, 25.0       # slab thickness; hollow for the tweeter's terminals
litres = lambda f, a, b: float(np.trapezoid(f(np.linspace(a, b, 4001)), np.linspace(a, b, 4001))) / 1e6
v_cone = litres(lambda y: math.pi * cone(y) ** 2, Y_BASE, Y_TIP) - math.pi * (HOLLOW_D / 2) ** 2 * HOLLOW_T / 1e6
v_collar = litres(lambda y: math.pi * (bulb(y) ** 2 - R_IN ** 2), Y_COLLAR, Y_BASE)
dense = dict(cone_l=round(v_cone, 2), collar_l=round(v_collar, 2), total_l=round(v_cone + v_collar, 2),
             whole_space_behind_the_seat_l=3.1,
             base_block_mm=dict(d_front=round(2 * R_BASE), d_back=round(2 * cone(Y_BASE + T_SLAB)), thick=T_SLAB),
             tip_block_mm=dict(d_front=round(2 * cone(Y_BASE + T_SLAB)), thick=Y_TIP - Y_BASE - T_SLAB),
             collar_mm=dict(d_in=2 * R_IN, d_front=round(2 * float(bulb(Y_COLLAR))), d_back=round(2 * R_BASE), thick=Y_BASE - Y_COLLAR))
slant = math.hypot(R_BASE, Y_TIP - Y_BASE)
collar_wrap = (Y_BASE - Y_COLLAR) + (float(bulb(Y_COLLAR)) - R_IN) + (R_BASE - R_IN) + math.hypot(R_BASE - float(bulb(Y_COLLAR)), Y_BASE - Y_COLLAR)
fleece = dict(liner_circle_d=500, liner_reaches_r=round(slant + R_BASE - 250), patch_d=120,
              collar_wrap_mm=[450, 10 * math.ceil((collar_wrap + 25) / 10)], piece_for_one_speaker_mm=[1000, 650])

# ---- light fill
P_R3 = [g for g in REP['wool']['gates'] if g['leg'] == 'run3'][0]['fins'][0]['eye_world'][1]   # plane of run 3's net
Y_STAR = 138.0; R_STAR = 88.0                        # the five holes nearest the rear edge of the cage's ribs
pocket = lambda c: litres(lambda y: math.pi * len(c) / 15 * np.maximum(mean_r(list(c))(y) ** 2 - cone(y) ** 2, 0), Y_BASE, Y_TIP)
zones = [('bulb, beside the cage, pocket(s) between the ribs: ' + n, pocket(c)) for n, c in POCKETS.items()]
zones += [('bulb, behind the cage up to the thread star', litres(lambda y: math.pi * bulb(y) ** 2, Y_TIP, Y_STAR)),
         ('bulb, from the star to the joint', litres(lambda y: math.pi * bulb(y) ** 2, Y_STAR, 205.0)),
         ('rear cap', math.pi * RB ** 2 * math.pi * (Z4 - Z3) / 2 / 1e6),
         ('run 3, joint to its holders', math.pi * RB ** 2 * (205.0 - P_R3) / 1e6)]
light = [dict(where=n, litres=round(v, 2), grams_6_denier=round(v * GPL)) for n, v in zones]

# ---- threads
gate = {g['leg']: [np.array(f['eye_world']) for f in g['fins']] for g in REP['wool']['gates']}


def route(pts, spare=200.0):
    return round((sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])) + spare) / 1000.0, 2)


HOOK_AZ = [36 + 24 * m for m in range(15) if m % 3]  # cage hooks, degrees from straight down, as in the build script
star = [np.array([R_STAR * math.sin(math.radians(36 + 72 * k)), Y_STAR, Z4 - R_STAR * math.cos(math.radians(36 + 72 * k))]) for k in range(5)]
ring4 = lambda e: [e[0], e[2], e[3], e[1], e[0]]     # two crossing lines and two sides
r3 = gate['run3']; d55, d90, d125 = gate['bend55'], gate['bend90'], gate['bend125']
threads = [dict(where='cage: one thread per hook eye, ten in all', each_m=0.5, number=10),
           dict(where='cage: loop dia 130 in front of the collar', each_m=0.6, number=1),
           dict(where='bulb: star through the rearmost hole of the five cage ribs', each_m=route([star[i] for i in (0, 2, 4, 1, 3, 0)]), number=1),
           dict(where='rear cap, dome: zigzag over its three pairs', each_m=route([d55[0], d55[1], d90[0], d90[1], d125[0], d125[1]]), number=1),
           dict(where='rear cap, upper leg', each_m=route(ring4(gate['head_leg'])), number=1),
           dict(where='rear cap, lower leg', each_m=route(ring4(gate['body_leg'])), number=1),
           dict(where='run 3: three lines across and three along the wall', each_m=route([r3[i] for i in (0, 3, 4, 1, 2, 5, 0)]), number=1)]
total = sum(t['each_m'] * t['number'] for t in threads)
json.dump(dict(dense=dense, fleece=fleece, light=light, light_total_l=round(sum(v for _, v in zones), 1),
               light_total_g=round(sum(v for _, v in zones) * GPL), threads=threads, thread_total_m=round(total, 1)),
          open(os.path.join(OUT, 'padding.json'), 'w', encoding='utf-8'), indent=1)
print(json.dumps(json.load(open(os.path.join(OUT, 'padding.json'))), indent=1))
print('cage: wall %.0f mm below the axis at its wide end, %.0f above' % (bulb_bottom(Y_BASE), bulb_top(Y_BASE)))

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})


# ---- drawing 1: where
fig, ax = plt.subplots(figsize=(13, 9.6))
yy = np.linspace(Y_BASE, 205, 300)
ax.add_patch(Polygon(np.vstack([np.c_[yy, Z4 + bulb_top(yy)], np.c_[yy[::-1], Z4 - bulb_bottom(yy[::-1])]]), fc=BLUE, ec='none', zorder=1))
ax.add_patch(Wedge((205.1, ZMID), RB + (Z4 - Z3) / 2, -90, 90, width=2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Rectangle((P_R3, Z3 - RB), 205.1 - P_R3, 2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Polygon([(Y_BASE, Z4 + R_BASE), (Y_TIP, Z4), (Y_BASE, Z4 - float(bulb_bottom(Y_BASE)))], fc=ORANGE, ec=RED, lw=1.5, zorder=2))
ax.add_patch(Rectangle((Y_BASE, Z4 - HOLLOW_D / 2), HOLLOW_T, HOLLOW_D, fc='white', ec=RED, lw=1.2, zorder=3))
for s in (1, -1):
    ax.add_patch(Polygon([(Y_COLLAR, Z4 + s * R_IN), (Y_COLLAR, Z4 + s * bulb(Y_COLLAR)), (Y_BASE, Z4 + s * R_BASE), (Y_BASE, Z4 + s * R_IN)], fc=ORANGE, ec=RED, lw=1.5, zorder=2))
ax.add_patch(Rectangle((Y_MAG0, Z4 - R_MAG), Y_MAG1 - Y_MAG0, 2 * R_MAG, fc='#b9bdc1', ec='k', lw=1, zorder=3))
ax.add_patch(Polygon([(Y_FLANGE, Z4 + 87.5), (Y_SEAT, Z4 + 87.5), (Y_SEAT, Z4 + 71), (Y_MAG0, Z4 + 56), (Y_MAG0, Z4 - 56), (Y_SEAT, Z4 - 71), (Y_SEAT, Z4 - 87.5), (Y_FLANGE, Z4 - 87.5)], fc='#dfe2e5', ec='k', lw=1, zorder=3))
for name, segs in SEC['segments'].items():
    for y0, z0, y1, z1 in segs:
        ax.plot([y0, y1], [z0, z1], color=GREY, lw=1.0, zorder=4)
for ring in ('head_leg', 'body_leg', 'run3'):
    e = np.array(gate[ring]); ax.plot(e[:, 1], e[:, 2], 'o', color=GREEN, ms=7, zorder=6)
    ax.plot([e[:, 1].min(), e[:, 1].max()] if ring == 'run3' else e[[0, 1], 1], [e[:, 2].min(), e[:, 2].max()] if ring == 'run3' else e[[0, 1], 2], color=GREEN, lw=2, zorder=5)
for ring in ('bend55', 'bend90', 'bend125'):
    ax.plot(gate[ring][0][1], gate[ring][0][2], 's', color=GREEN, ms=8, zorder=6)
ax.plot([Y_STAR, Y_STAR], [Z4 - R_STAR, Z4 + R_STAR], color=GREEN, lw=2, zorder=5); ax.plot([Y_STAR] * 2, [Z4 - R_STAR, Z4 + R_STAR], 'o', color=GREEN, ms=7, zorder=6)
ax.plot([-1.8] * 2, [Z4 - 66.6, Z4 + 66.6], 'o', color=GREEN, ms=7, zorder=6)


def note(text, xy, at, **k):
    ax.annotate(text, xy, at, fontsize=11, ha=k.pop('ha', 'left'), va='center', zorder=9, arrowprops=dict(arrowstyle='-', color='k', lw=0.9),
                bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#999999', lw=0.8))


note('driver', (-100, Z4 + 20), (-190, Z4 + 20), ha='right')
note('collar: rockwool in fleece,\ntwo half rings round the magnet', (-55, Z4 + 85), (-190, Z4 + 235), ha='right')
note('cage: rockwool in fleece,\nwidest end behind the magnet', (10, Z4 + 25), (-135, Z4 + 265))
note('hollow for the tweeter terminals', (-26, Z4 - 10), (-190, Z4 - 60), ha='right')
note('green dots: eyes of the ten cage hooks', (-1.8, Z4 - 66.6), (-190, Z4 - 120), ha='right')
note('thread star through the\nrearmost hole of each cage rib', (Y_STAR, Z4 + 60), (150, Z4 + 235))
note('light polyester fill\n(all blue areas)', (330, ZMID + 40), (430, ZMID + 160))
note('thread nets in both legs of the cap', (240, Z3 + 20), (430, Z3 - 60))
note('three threads across the dome\n(green squares)', (302, ZMID), (430, ZMID - 5))
note('run 3: the fill ends at this net;\nno fill beyond it', (161, Z3 - 30), (-190, Z3 - 45), ha='right')
note('both lower bends and the tapered\nduct to the mouth stay EMPTY', (110, 120), (250, 130))
ax.set_xlim(-440, 680); ax.set_ylim(-15, 765); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Where the absorbing material goes (speaker cut in half, front on the left)', fontsize=14, loc='left')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'padding_1_where.png'), dpi=110); plt.close(fig)

# ---- drawing 2: threads, all seen along the pipe
fig, axs = plt.subplots(2, 2, figsize=(13, 13.2))


def frame(a, title, r=RB, lim=130):
    a.add_patch(Circle((0, 0), r, fc='#f3f5f7', ec=GREY, lw=2)); a.set_xlim(-lim, lim); a.set_ylim(-lim - 8, lim); a.set_aspect('equal'); a.axis('off'); a.set_title(title, fontsize=12.5)


def lace(a, pts, order, labels=True):
    q = [pts[i] for i in order]
    a.plot([p[0] for p in q], [p[1] for p in q], color=GREEN, lw=2.2, zorder=4)
    a.plot([p[0] for p in pts], [p[1] for p in pts], 'o', color='white', mec=GREEN, mew=2, ms=11, zorder=5)
    if labels:
        for step, i in enumerate(order[:-1] if order[0] == order[-1] else order):
            p = np.array(pts[i]); a.text(*(p * (1 + 18 / np.linalg.norm(p))), str(step + 1), ha='center', va='center', fontsize=12, fontweight='bold', zorder=6)


a = axs[0][0]; frame(a, 'A. Cage, seen from the driver opening:\nten threads from the hook eyes to a loop round the magnet', R_BASE)
a.add_patch(Wedge((0, 0), R_BASE - 1, -84, 264, width=R_BASE - R_IN - 1, fc=ORANGE, ec='none', alpha=0.45))
a.add_patch(Circle((0, 0), R_MAG, fc='#b9bdc1', ec='k')); a.text(0, 0, 'magnet\nØ102', ha='center', va='center')
a.add_patch(Circle((0, 0), 65, fc='none', ec=GREEN, lw=2.6))
for az in HOOK_AZ:
    u = np.array([-math.sin(math.radians(az)), -math.cos(math.radians(az))])
    a.plot(*np.c_[u * 66.6, u * (R_BASE - 2)], color=GREEN, lw=2, ls=(0, (2, 1.4)), zorder=4); a.plot(*(u * 66.6), 'o', color='white', mec=GREEN, mew=2, ms=9, zorder=5)
a.text(0, -128, 'gap at the bottom: the two cables pass here', ha='center', fontsize=10.5)
a = axs[0][1]; frame(a, 'B. Bulb, seen from the rear opening:\nstar through the rearmost hole of the five ribs', float(bulb(Y_STAR)))
pts = [(-s[0], s[2] - Z4) for s in star]              # seen from behind: +X is on the left
for p in pts:
    u = np.array(p) / R_STAR; a.plot(*np.c_[u * 62, u * (float(bulb(Y_STAR)) - 1)], color='#c3c8cd', lw=4, zorder=2)
lace(a, pts, (0, 2, 4, 1, 3, 0)); a.text(0, -128, 'numbers: the order of the thread', ha='center', fontsize=10.5)
a = axs[1][0]; frame(a, 'C. Rear cap, seen from its joint face: both legs,\nand the zigzag over the dome behind them', 0.1, 205)
for leg, zc in (('head_leg', Z4), ('body_leg', Z3)):
    a.add_patch(Circle((0, zc - ZMID), RB, fc='#f3f5f7', ec=GREY, lw=2))
    e = [np.array((q[0], q[2] - ZMID)) for q in gate[leg]]; q = ring4(e); a.plot([v[0] for v in q], [v[1] for v in q], color=GREEN, lw=2.2); a.plot([v[0] for v in e], [v[1] for v in e], 'o', color='white', mec=GREEN, mew=2, ms=10)
z = [np.array((q[0], q[2] - ZMID)) for q in (*d55, *d90, *d125)]
a.plot([v[0] for v in z], [v[1] for v in z], color=RED, lw=1.8, ls='--', zorder=6); a.plot([v[0] for v in z], [v[1] for v in z], 's', color='white', mec=RED, mew=2, ms=9, zorder=7)
a.text(0, -208, 'green: leg nets (last); red dashes: dome zigzag (first)', ha='center', fontsize=10.5)
a = axs[1][1]; frame(a, 'D. Run 3 in the body, seen from the joint face:\nsix eyes, 44 mm inside the pipe')
lace(a, [(-q[0], q[2] - Z3) for q in r3], (0, 3, 4, 1, 2, 5, 0)); a.text(0, -128, 'lace this net before the fill goes in', ha='center', fontsize=10.5)
fig.tight_layout(h_pad=2); fig.savefig(os.path.join(OUT, 'padding_2_threads.png'), dpi=105); plt.close(fig)

# ---- drawing 3: cut pattern
fig, axs = plt.subplots(2, 1, figsize=(13, 12.5), gridspec_kw=dict(height_ratios=(1, 1.15)))
a = axs[0]; b = dense['base_block_mm']; c = dense['collar_mm']; t = dense['tip_block_mm']
a.set_title('Rockwool for one speaker, from a slab %d mm thick (top view above, side view below)' % T_SLAB, fontsize=13, loc='left')
for cx, do, di in ((130, b['d_front'], HOLLOW_D), (410, c['d_back'], c['d_in']), (620, t['d_front'], 0)):
    a.add_patch(Circle((cx, 150), do / 2, fc=ORANGE, ec=RED, lw=1.5, alpha=0.75))
    if di:
        a.add_patch(Circle((cx, 150), di / 2, fc='white', ec=RED, lw=1.5))
    if di:
        a.plot([cx - do / 2 - 8, cx - di / 2], [150, 150], color='k', lw=1.4, ls='--'); a.plot([cx + di / 2, cx + do / 2 + 8], [150, 150], color='k', lw=1.4, ls='--')
a.add_patch(Polygon([(130 - b['d_front'] / 2, -60), (130 + b['d_front'] / 2, -60), (130 + b['d_back'] / 2, 0), (130 - b['d_back'] / 2, 0)], fc=ORANGE, ec=RED, alpha=0.75))
a.add_patch(Rectangle((130 - HOLLOW_D / 2, -60), HOLLOW_D, HOLLOW_T, fc='white', ec=RED))
for s in (1, -1):
    a.add_patch(Polygon([(410 + s * c['d_in'] / 2, -60), (410 + s * c['d_front'] / 2, -60), (410 + s * c['d_back'] / 2, -60 + c['thick']), (410 + s * c['d_in'] / 2, -60 + c['thick'])], fc=ORANGE, ec=RED, alpha=0.75))
a.add_patch(Polygon([(620 - t['d_front'] / 2, -60), (620 + t['d_front'] / 2, -60), (620, -60 + t['thick'])], fc=ORANGE, ec=RED, alpha=0.75))
a.text(130, -72, '1. Base: Ø%d to Ø%d, %d thick\nhollow Ø%d × %d in the wide face; cut in two halves' % (b['d_front'], b['d_back'], b['thick'], HOLLOW_D, HOLLOW_T), ha='center', va='top')
a.text(410, -72, '2. Collar: hole Ø%d; outside Ø%d in front,\nØ%d behind; %d thick; cut in two halves' % (c['d_in'], c['d_front'], c['d_back'], c['thick']), ha='center', va='top')
a.text(620, -72, '3. Tip: Ø%d to a point,\n%d thick' % (t['d_front'], t['thick']), ha='center', va='top')
a.text(700, 150, 'dashed: cut in two here.\nThe narrow side of 1 and 3\nfaces the rear; the narrow\nside of 2 faces the driver.', va='center')
a.set_xlim(-10, 900); a.set_ylim(-125, 285); a.set_aspect('equal'); a.axis('off')
a = axs[1]; W, H = fleece['piece_for_one_speaker_mm']; cw, ch = fleece['collar_wrap_mm']
a.set_title('Fleece for one speaker, from a piece %.2f × %.2f m' % (W / 1000, H / 1000), fontsize=13, loc='left')
a.add_patch(Rectangle((0, 0), W, H, fc='#eef2ee', ec='k', lw=1.5))
a.add_patch(Circle((255, 255), 250, fc='#cfdccf', ec=GREEN, lw=1.8)); a.add_patch(Circle((255, 255), 240, fc='none', ec=GREEN, lw=1.2, ls='--'))
a.text(255, 255, '1. Cage liner, Ø500\nrunning thread 10 mm\nfrom the edge (dashed)', ha='center', va='center')
for k in (0, 1):
    a.add_patch(Rectangle((530, 10 + k * (ch + 15)), cw, ch, fc='#cfdccf', ec=GREEN, lw=1.8)); a.text(530 + cw / 2, 10 + k * (ch + 15) + ch / 2, '2. Wrap for one half of the collar\n%d × %d mm' % (cw, ch), ha='center', va='center')
a.add_patch(Circle((70, 580), 60, fc='#cfdccf', ec=GREEN, lw=1.8)); a.text(140, 580, '3. Patch, Ø120', va='center')
a.set_xlim(-10, W + 10); a.set_ylim(-10, H + 10); a.set_aspect('equal'); a.axis('off')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'padding_3_cut.png'), dpi=105); plt.close(fig)
