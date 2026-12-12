"""padding.py - how much absorbing material goes where, how to cut it, and which thread goes through which eye.

Run after analysis/section_outline.py, with ordinary Python (numpy, matplotlib):
  python analysis/padding.py
Reads tl_v2_report.json and analysis/padding/section.json; writes analysis/padding/padding.json and three drawings.

Rule of the design: material goes only where the print has hooks, and it is held by the hooks AND by thread through
their holes. That means the cage behind the driver, the rear cap and the start of run 3. The air passes the cage at
its sides; nothing is put there (bulb_airflow.py works out what little the cage resists).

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
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle, Wedge

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'padding')
REP = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))
SEC = json.load(open(os.path.join(OUT, 'section.json')))
P = REP['params']; Z3, Z4, ZMID = P['Z3'], P['Z4'], P['ZMID']
RB = 87.5                                            # pipe radius in the cap and run 3
BY, BW = np.array(SEC['bulb'])[:, 0], np.array(SEC['bulb'])[:, 1:]          # bulb: inner radius in 15 directions
mean_r = lambda cols: (lambda y: np.interp(y, BY, np.sqrt((BW[:, cols] ** 2).mean(axis=1))))
bulb = mean_r(range(15))                             # mean inner radius
GPL = 18.8                                           # g per litre for 1 000 Pa s/m2 with 6 denier polyester; grows with the square root
DENSE, LOOSE = 4000.0, 500.0                         # planned flow resistivity, Pa s/m2: first third of the cap; from there to run 3's net
ANG_1 = 55.0                                         # degrees round the cap's bend: the dome's first pair of hooks, where the dense part ends
ORANGE, BLUE, DARK, GREY, RED, GREEN = '#d9822b', '#b9d6ee', '#5a97cc', '#5b6168', '#c0392b', '#2e7d4f'

# ---- rockwool in the cage. Driver (SICA drawing): flange front at Y -122.6, basket 45.0 deep, then the magnet, 34 long, dia 102.
Y_FLANGE = -122.6; Y_MAG0, Y_MAG1, R_MAG = Y_FLANGE + 45.0, Y_FLANGE + 79.0, 51.0
Y_SEAT = Y_FLANGE + 6.5
Y_RIM, Y_TIP = -38.0, 67.0                           # inner face of the cage: widest end and point
R_RIM = float(bulb(Y_RIM))
cone = lambda y: 2.0 + (R_RIM - 2.0) * (Y_TIP - y) / (Y_TIP - Y_RIM)
HOOKS = REP['cage_hooks']; R_EYE, Y_EYE = HOOKS['hoop_r'], HOOKS['eyes_at_y']
T_SLAB = 60.0; Y_WOOL = 2.0                          # slab thickness; front face of the rockwool, just behind the eyes
litres = lambda f, a, b: float(np.trapezoid(f(np.linspace(a, b, 4001)), np.linspace(a, b, 4001))) / 1e6
d_front, d_back = 2 * cone(Y_WOOL), 2 * cone(Y_WOOL + T_SLAB)
rockwool = dict(litres=round(litres(lambda y: math.pi * cone(y) ** 2, Y_WOOL, Y_WOOL + T_SLAB), 2),
                d_front_mm=round(d_front), d_back_mm=round(d_back), thick_mm=T_SLAB)
reach = d_back / 2 + math.hypot((d_front - d_back) / 2, T_SLAB) + d_front / 2     # from the middle of the back, up the side, to the middle of the front
D_FLEECE = 10 * math.ceil((2 * reach + 30) / 10)     # the drawstring, 10 mm from the edge, then just closes in the middle
fleece = dict(circle_d_mm=D_FLEECE, needed_to_the_middle_mm=round(2 * reach), piece_for_one_speaker_mm=[D_FLEECE + 10, D_FLEECE + 10])

# ---- light fill
gate = {g['leg']: [np.array(f['eye_world']) for f in g['fins']] for g in REP['wool']['gates']}
P_R3 = gate['run3'][0][1]                            # plane of run 3's net
gpl = lambda sigma: GPL * math.sqrt(sigma / 1000.0)
V_CAP = math.pi * RB ** 2 * math.pi * (Z4 - Z3) / 2 / 1e6
zones = [('rear cap, upper leg: joint to the first pair of dome hooks', V_CAP * ANG_1 / 180, DENSE),
         ('rear cap, the rest: dome and lower leg', V_CAP * (1 - ANG_1 / 180), LOOSE),
         ('run 3, joint to its net', math.pi * RB ** 2 * (205.0 - P_R3) / 1e6, LOOSE)]
light = [dict(where=n, litres=round(v, 2), pa_s_m2=g, g_per_l=round(gpl(g), 1), grams_6_denier=round(v * gpl(g))) for n, v, g in zones]
total_l, total_g = sum(v for _, v, _ in zones), sum(v * gpl(g) for _, v, g in zones)
# the same zones along the line, for the acoustic model: the cap starts 321.4 mm from the driver and ends at 616.7 mm
S_A, S_B, S_END = 0.3214, 0.6167, 0.65
s_1 = round(S_A + (S_B - S_A) * ANG_1 / 180, 4)
json.dump(dict(note='light fill along the line, distances from the driver; used by tl_v2_acoustic.py',
               zones=[dict(s_from_m=S_A, s_to_m=s_1, pa_s_m2=DENSE), dict(s_from_m=s_1, s_to_m=S_END, pa_s_m2=LOOSE)]),
          open(os.path.join(OUT, 'fill.json'), 'w'), indent=1)


# ---- threads
def route(pts, spare=200.0):
    return round((sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])) + spare) / 1000.0, 2)


HOOK_AZ = [36 + 24 * m for m in range(15) if m % 3]  # cage hooks, degrees from straight down, as in the build script
assert len(HOOK_AZ) == HOOKS['count']
hook = [np.array([R_EYE * math.sin(math.radians(a)), Y_EYE, Z4 - R_EYE * math.cos(math.radians(a))]) for a in HOOK_AZ]
STAR = [3 * k % 10 for k in range(11)]               # every third hook: one thread passes all ten eyes and comes back
ring4 = lambda e: [e[0], e[2], e[3], e[1], e[0]]     # two crossing lines and two sides
r3 = gate['run3']; d55, d90, d125 = gate['bend55'], gate['bend90'], gate['bend125']
threads = [dict(where='cage: star through the ten hook eyes', each_m=route([hook[i] for i in STAR]), number=1),
           dict(where='rear cap, dome: zigzag over its three pairs', each_m=route([d55[0], d55[1], d90[0], d90[1], d125[0], d125[1]]), number=1),
           dict(where='rear cap, upper leg', each_m=route(ring4(gate['head_leg'])), number=1),
           dict(where='rear cap, lower leg', each_m=route(ring4(gate['body_leg'])), number=1),
           dict(where='run 3: three lines across and three along the wall', each_m=route([r3[i] for i in (0, 3, 4, 1, 2, 5, 0)]), number=1)]
total = sum(t['each_m'] * t['number'] for t in threads)
json.dump(dict(rockwool=rockwool, fleece=fleece, light=light, light_total_l=round(total_l, 1),
               light_total_g=round(total_g), threads=threads, thread_total_m=round(total, 1)),
          open(os.path.join(OUT, 'padding.json'), 'w', encoding='utf-8'), indent=1)
print(json.dumps(json.load(open(os.path.join(OUT, 'padding.json'))), indent=1))

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11})


def side_hook(a, z, s, k=1.0, **kw):
    """one cage hook from the side: arrowhead towards the driver, stem back to the hoop; s = +1 above the axis, -1 below"""
    pts = [(-6.75, 0), (-1.3, 5.35), (3.2, 1.2), (9.2, 1.2), (9.2, -1.2), (3.2, -1.2), (-1.3, -5.35)]
    a.add_patch(Polygon([(y, z + s * r * k) for y, r in pts], fc=GREY, ec='k', lw=0.6, **kw))


# ---- drawing 1: where
fig, ax = plt.subplots(figsize=(13, 9.6))
ax.add_patch(Wedge((205.1, ZMID), RB + (Z4 - Z3) / 2, -90, 90, width=2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Wedge((205.1, ZMID), RB + (Z4 - Z3) / 2, 90 - ANG_1, 90, width=2 * RB, fc=DARK, ec='none', zorder=1))
ax.add_patch(Rectangle((P_R3, Z3 - RB), 205.1 - P_R3, 2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Polygon([(Y_WOOL, Z4 + d_front / 2), (Y_WOOL + T_SLAB, Z4 + d_back / 2), (Y_WOOL + T_SLAB, Z4 - d_back / 2), (Y_WOOL, Z4 - d_front / 2)], fc=ORANGE, ec=RED, lw=1.5, zorder=3))
ax.add_patch(Rectangle((Y_MAG0, Z4 - R_MAG), Y_MAG1 - Y_MAG0, 2 * R_MAG, fc='#b9bdc1', ec='k', lw=1, zorder=3))
ax.add_patch(Polygon([(Y_FLANGE, Z4 + 87.5), (Y_SEAT, Z4 + 87.5), (Y_SEAT, Z4 + 71), (Y_MAG0, Z4 + 56), (Y_MAG0, Z4 - 56), (Y_SEAT, Z4 - 71), (Y_SEAT, Z4 - 87.5), (Y_FLANGE, Z4 - 87.5)], fc='#dfe2e5', ec='k', lw=1, zorder=3))
for name, segs in SEC['segments'].items():
    for y0, z0, y1, z1 in segs:
        ax.plot([y0, y1], [z0, z1], color=GREY, lw=1.0, zorder=4)
for s in (1, -1):                                    # the air's way past the cage
    side_hook(ax, Z4 + s * R_EYE, s, zorder=5)
    ax.add_patch(FancyArrowPatch((-70, Z4 + s * 76), (150, Z4 + s * 52), connectionstyle='arc3,rad=%.2f' % (-0.36 if s > 0 else 0.22), arrowstyle='-|>', mutation_scale=20, color='#1f6fb5', lw=2.4, zorder=6))
for ring in ('head_leg', 'body_leg', 'run3'):
    e = np.array(gate[ring]); ax.plot(e[:, 1], e[:, 2], 'o', color=GREEN, ms=7, zorder=6)
    ax.plot([e[:, 1].min(), e[:, 1].max()] if ring == 'run3' else e[[0, 1], 1], [e[:, 2].min(), e[:, 2].max()] if ring == 'run3' else e[[0, 1], 2], color=GREEN, lw=2, zorder=5)
for ring in ('bend55', 'bend90', 'bend125'):
    ax.plot(gate[ring][0][1], gate[ring][0][2], 's', color=GREEN, ms=8, zorder=6)
ax.plot([Y_EYE] * 2, [Z4 - R_EYE, Z4 + R_EYE], color=GREEN, lw=2.4, zorder=6); ax.plot([Y_EYE] * 2, [Z4 - R_EYE, Z4 + R_EYE], 'o', color=GREEN, ms=7, zorder=7)


def note(text, xy, at, **k):
    ax.annotate(text, xy, at, fontsize=11, ha=k.pop('ha', 'left'), va='center', zorder=9, arrowprops=dict(arrowstyle='-', color='k', lw=0.9),
                bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#999999', lw=0.8))


note('driver', (-100, Z4 + 20), (-190, Z4 + 20), ha='right')
note('round the magnet: EMPTY', (-60, Z4 + 78), (-190, Z4 + 235), ha='right')
note('cage: rockwool in fleece, behind the driver,\non the ten hooks', (14, Z4 + 25), (-150, Z4 + 270))
note('green: thread through\nthe holes of the ten hooks', (Y_EYE, Z4 - 45), (-190, Z4 - 70), ha='right')
note('blue arrows: the air passes\nthe cage at its sides', (95, Z4 + 92), (190, Z4 + 235))
note('dark blue: polyester, packed denser,\n%d g between the joint and the first\npair of dome hooks' % light[0]['grams_6_denier'], (262, Z4 + 20), (430, Z4 + 120))
note('light blue: polyester, loose, %d g' % (light[1]['grams_6_denier'] + light[2]['grams_6_denier']), (340, ZMID + 10), (430, ZMID + 75))
note('thread nets in both legs of the cap', (240, Z3 + 20), (430, Z3 - 60))
note('three threads across the dome\n(green squares)', (302, ZMID), (430, ZMID - 15))
note('run 3: the fill ends at this net;\nno fill beyond it', (161, Z3 - 30), (-190, Z3 - 45), ha='right')
note('both lower bends and the tapered\nduct to the mouth: EMPTY', (110, 120), (250, 130))
ax.set_xlim(-440, 700); ax.set_ylim(-15, 775); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Where the absorbing material goes (speaker cut in half, front on the left)', fontsize=14, loc='left')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'padding_1_where.png'), dpi=110); plt.close(fig)

# ---- drawing 2: hooks and threads
fig, axs = plt.subplots(2, 2, figsize=(13, 13.2))


def frame(a, title, r=RB, lim=130):
    a.add_patch(Circle((0, 0), r, fc='#f3f5f7', ec=GREY, lw=2)); a.set_xlim(-lim, lim); a.set_ylim(-lim - 8, lim); a.set_aspect('equal'); a.axis('off'); a.set_title(title, fontsize=12.5)


def lace(a, pts, order, out=18):
    q = [pts[i] for i in order]
    a.plot([p[0] for p in q], [p[1] for p in q], color=GREEN, lw=2.2, zorder=4)
    a.plot([p[0] for p in pts], [p[1] for p in pts], 'o', color='white', mec=GREEN, mew=2, ms=11, zorder=5)
    for step, i in enumerate(order[:-1]):
        p = np.array(pts[i]); a.text(*(p * (1 + out / np.linalg.norm(p))), str(step + 1), ha='center', va='center', fontsize=12, fontweight='bold', zorder=6)


R_AT = float(bulb(Y_EYE))
a = axs[0][0]; frame(a, 'A. Cage, seen from the driver opening:\none thread through the holes of all ten hooks', R_AT, 150)
a.add_patch(Circle((0, 0), d_front / 2, fc=ORANGE, ec=RED, lw=1.2, alpha=0.55))
a.text(0, 0, 'rockwool\nin fleece', ha='center', va='center', fontsize=11, zorder=6)
for t in (90, 210, 330):
    a.text(108 * math.cos(math.radians(t)), 108 * math.sin(math.radians(t)), 'air', ha='center', va='center', fontsize=12, color='#1f6fb5', fontweight='bold')
lace(a, [(p[0] * 1.0, p[2] - Z4) for p in hook], STAR, 17)
a.text(0, -155, 'numbers: the order of the thread; knot the ends at 1', ha='center', fontsize=10.5)
a = axs[0][1]; a.set_title('B. One of the ten cage hooks, from the side', fontsize=12.5)
slope = (R_RIM - 2) / (Y_TIP - Y_RIM)
a.add_patch(Polygon([(Y_WOOL, 40), (Y_WOOL, cone(Y_WOOL)), (Y_WOOL + (cone(Y_WOOL) - 40) / slope, 40)], fc=ORANGE, ec=RED, lw=2, alpha=0.75))
yb = np.array([-14.0, 33.0]); a.add_patch(Polygon(np.vstack([np.c_[yb, cone(yb)], np.c_[yb[::-1], cone(yb[::-1]) + 3.8]]), fc='#b9b09a', ec='k', lw=0.8))
side_hook(a, R_EYE, 1, zorder=5)
a.add_patch(Polygon([(Y_EYE - 2.2, R_EYE), (Y_EYE, R_EYE + 2), (Y_EYE + 2.2, R_EYE), (Y_EYE, R_EYE - 2)], fc='white', ec='k', lw=0.6, zorder=6))
a.add_patch(Circle((Y_EYE, R_EYE), 0.9, fc=GREEN, ec='k', lw=0.6, zorder=7)); a.plot([Y_EYE, Y_EYE], [R_EYE, 40], color=GREEN, lw=3, zorder=6)
for text, xy, at in (('thread through the hole,\nthen across the front', (Y_EYE, 50), (-27, 48)), ('hook: its point comes\nout through the fleece', (-5, R_EYE), (-27, 67)),
                     ('rockwool in fleece,\npushed onto the hooks', (12, 52), (20, 44)), ('bar of the cage', (-8, cone(-8) + 2), (4, 88))):
    a.annotate(text, xy, at, fontsize=10.5, va='center', arrowprops=dict(arrowstyle='-', lw=0.9), bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#999999', lw=0.8), zorder=9)
a.text(17, 72, 'the air passes\non this side', color='#1f6fb5', fontweight='bold', fontsize=11); a.text(-28, 86, '← driver', fontsize=12, fontweight='bold'); a.set_xlim(-29, 41); a.set_ylim(38, 95); a.set_aspect('equal'); a.axis('off')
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
fig, axs = plt.subplots(1, 2, figsize=(13, 6.6), gridspec_kw=dict(width_ratios=(1, 1.5)))
a = axs[0]; a.set_title('Rockwool for one speaker,\nfrom a slab %d mm thick' % T_SLAB, fontsize=13, loc='left')
a.add_patch(Circle((0, 130), d_front / 2, fc=ORANGE, ec=RED, lw=1.5, alpha=0.75)); a.add_patch(Circle((0, 130), d_back / 2, fc='none', ec=RED, lw=1.2, ls='--'))
a.add_patch(Polygon([(-d_front / 2, -45), (d_front / 2, -45), (d_back / 2, -45 + T_SLAB), (-d_back / 2, -45 + T_SLAB)], fc=ORANGE, ec=RED, lw=1.5, alpha=0.75))
a.text(0, -55, 'Ø%d in front, Ø%d behind, %d thick\n(above: from the front; below: from the side)' % (round(d_front), round(d_back), T_SLAB), ha='center', va='top')
a.set_xlim(-115, 115); a.set_ylim(-90, 215); a.set_aspect('equal'); a.axis('off')
a = axs[1]; R = D_FLEECE / 2
a.set_title('Fleece for one speaker, from a piece %.2f × %.2f m' % tuple(v / 1000 for v in fleece['piece_for_one_speaker_mm']), fontsize=13, loc='left')
a.add_patch(Rectangle((-R - 5, -R - 5), 2 * R + 10, 2 * R + 10, fc='#eef2ee', ec='k', lw=1.5))
a.add_patch(Circle((0, 0), R, fc='#cfdccf', ec=GREEN, lw=1.8)); a.add_patch(Circle((0, 0), R - 10, fc='none', ec=GREEN, lw=1.4, ls='--')); a.add_patch(Circle((0, 0), d_back / 2, fc=ORANGE, ec=RED, lw=1.2))
a.text(0, 45, 'circle Ø%d' % D_FLEECE, ha='center', fontsize=12); a.text(0, -40, 'stand the narrow end\nof the rockwool here', ha='center', va='center'); a.text(0, -R + 85, 'dashed: drawstring, 10 mm from the edge;\npull it shut in the middle of the front', ha='center', va='center')
a.set_xlim(-R - 12, R + 12); a.set_ylim(-R - 12, R + 12); a.set_aspect('equal'); a.axis('off')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'padding_3_cut.png'), dpi=105); plt.close(fig)
