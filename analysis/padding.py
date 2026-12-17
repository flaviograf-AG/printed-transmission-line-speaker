"""padding.py - how much absorbing material goes where, how to cut it, and which thread goes through which eye.

Run after analysis/section_outline.py, with ordinary Python (numpy, matplotlib):
  python analysis/padding.py
Reads tl_v2_report.json and analysis/padding/section.json; writes analysis/padding/padding.json and three drawings.

Rule of the design: material goes only where the print has hooks, and it is held by the hooks AND by thread through
their holes. That means the cage behind the driver, the neck of the bulb, the rear cap and the start of run 3. The air passes the cage at
its sides; nothing is put there (bulb_airflow.py works out what little the cage resists).

The grams per litre come from Pelegrinis et al. 2015 (flow resistivity of polyester fibre from density and fibre
diameter); everything else here is the volume of plain solids and distances between points of the model. The cut
pattern has not been tried on a real speaker.

Prior art checked: nothing to reuse for this shape; numpy and matplotlib do the work.
"""
import json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle, Wedge

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import es_profile as es              # the driver's flange, screws and the ring's seam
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
ORANGE, BLUE, DARK, GREY, RED, GREEN, RING = '#d9822b', '#b9d6ee', '#5a97cc', '#5b6168', '#c0392b', '#2e7d4f', '#7d3c98'

# ---- rockwool in the cage. Driver (SICA drawing): flange front at Y -122.6, basket 45.0 deep, then the magnet, 34 long, dia 102.
Y_FLANGE = round(es.DRIVER_FRONT_Y, 1); Y_MAG0, Y_MAG1, R_MAG = Y_FLANGE + 45.0, Y_FLANGE + 79.0, 51.0
Y_SEAT = Y_FLANGE + 6.5
HOOKS = REP['cage_hooks']; R_EYE, Y_EYE = HOOKS['hoop_r'], HOOKS['eyes_at_y']
Y_RIM, Y_TIP = HOOKS['cage_rim_y'], HOOKS['cage_tip_y']     # inner face of the cage: widest end and point
R_RIM = float(bulb(Y_RIM))
cone = lambda y: 2.0 + (R_RIM - 2.0) * (Y_TIP - y) / (Y_TIP - Y_RIM)
Y_WOOL = round(Y_EYE + 3.8, 1)                       # front face of the rockwool, just behind the eyes
T_FRONT, T_BACK = 60.0, 40.0                         # two layers, both from a 60 mm slab
litres = lambda f, a, b: float(np.trapezoid(f(np.linspace(a, b, 4001)), np.linspace(a, b, 4001))) / 1e6
d_front, d_mid, d_back = (2 * cone(Y_WOOL + t) for t in (0.0, T_FRONT, T_FRONT + T_BACK))
D_OPEN = 2 * float(BW[0].min())                      # the driver opening: everything goes in through it, wrapped and closed on the table.
assert max(d_mid, math.hypot(d_front / 2, T_FRONT)) < D_OPEN - 15      # So three parcels: the back cone whole, the front layer in two halves
rockwool = dict(litres=round(litres(lambda y: math.pi * cone(y) ** 2, Y_WOOL, Y_WOOL + T_FRONT + T_BACK), 2), parcels=3,
                d_front_mm=round(d_front), d_middle_mm=round(d_mid), d_back_mm=round(d_back), front_thick_mm=T_FRONT, back_thick_mm=T_BACK, driver_opening_mm=round(D_OPEN))
# fleece: a circle with a drawstring 10 mm from its edge; it must reach from under the middle of the narrow face, up the
# side, to the middle of the wide face
slant = lambda d0, d1, t: math.hypot((d0 - d1) / 2, t)
reach_back = d_back / 2 + slant(d_mid, d_back, T_BACK) + d_mid / 2
G = 4 / (3 * math.pi)                                # middle of a half circle, as a share of its radius, from the straight edge
reach_half = (d_mid + d_front) / 2 * math.hypot(1, G) + slant(d_front, d_mid, T_FRONT)        # the long way, over the corner
D_BACK, D_HALF = (10 * math.ceil((2 * q + 30) / 10) for q in (reach_back, reach_half))
fleece = dict(circle_back_mm=D_BACK, circle_half_mm=D_HALF, number_of_halves=2, piece_for_one_speaker_mm=[D_HALF + 10, 2 * D_HALF + D_BACK + 20])

# ---- light fill
gate = {g['leg']: [np.array(f['eye_world']) for f in g['fins']] for g in REP['wool']['gates']}
P_R3 = gate['run3'][0][1]                            # plane of run 3's net
P_NECK = float(np.mean([e[1] for e in gate['neck']]))   # plane of the net in the bulb's neck
gpl = lambda sigma: GPL * math.sqrt(sigma / 1000.0)
V_CAP = math.pi * RB ** 2 * math.pi * (Z4 - Z3) / 2 / 1e6
zones = [('neck of the bulb, its net to the joint', litres(lambda y: math.pi * bulb(y) ** 2, P_NECK, 205.0), LOOSE),
         ('rear cap, upper leg: joint to the first pair of dome hooks', V_CAP * ANG_1 / 180, DENSE),
         ('rear cap, the rest: dome and lower leg', V_CAP * (1 - ANG_1 / 180), LOOSE),
         ('run 3, joint to its net', math.pi * RB ** 2 * (205.0 - P_R3) / 1e6, LOOSE)]
light = [dict(where=n, litres=round(v, 2), pa_s_m2=g, g_per_l=round(gpl(g), 1), grams_6_denier=round(v * gpl(g))) for n, v, g in zones]
total_l, total_g = sum(v for _, v, _ in zones), sum(v * gpl(g) for _, v, g in zones)
# the same zones along the line, for the acoustic model: the cap starts 321.4 mm from the driver and ends at 616.7 mm
S_NECK, S_A, S_B, S_END = round((P_NECK - Y_SEAT - 0.5) / 1000, 4), 0.3214, 0.6167, 0.65
s_1 = round(S_A + (S_B - S_A) * ANG_1 / 180, 4)
json.dump(dict(note='light fill along the line, distances from the driver; used by tl_v2_acoustic.py',
               zones=[dict(s_from_m=S_NECK, s_to_m=S_A, pa_s_m2=LOOSE), dict(s_from_m=S_A, s_to_m=s_1, pa_s_m2=DENSE), dict(s_from_m=s_1, s_to_m=S_END, pa_s_m2=LOOSE)]),
          open(os.path.join(OUT, 'fill.json'), 'w'), indent=1)


# ---- threads
def route(pts, spare=200.0):
    return round((sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])) + spare) / 1000.0, 2)


HOOK_AZ = [36 + 24 * m for m in range(15) if m % 3]  # cage hooks, degrees from straight down, as in the build script
assert len(HOOK_AZ) == HOOKS['count']
hook = [np.array([R_EYE * math.sin(math.radians(a)), Y_EYE, Z4 - R_EYE * math.cos(math.radians(a))]) for a in HOOK_AZ]
STAR = [3 * k % 10 for k in range(11)]               # every third hook: one thread passes all ten eyes and comes back
ring4 = lambda e: [e[0], e[2], e[3], e[1], e[0]]     # two crossing lines and two sides
r3, nk = gate['run3'], gate['neck']; PENTA = (0, 2, 4, 1, 3, 0); DOME = [gate['bend%d' % a] for a in (55, 72, 90, 108, 125)]
SHOE = [[DOME[k][(k + e) % 2] for k in range(5)] for e in (0, 1)]         # laced like a shoe: the two ends cross over at every pair
CROWN = gate['crown']; DIAMOND = [DOME[0][0], CROWN[0], DOME[0][1], CROWN[1], DOME[0][0]]     # the two eyes on the dome's outer wall and the first pair of hooks
threads = [dict(where='cage: star through the ten hook eyes', each_m=route([hook[i] for i in STAR]), number=1),
           dict(where='neck of the bulb: star through the five fins', each_m=route([nk[i] for i in PENTA]), number=1),
           dict(where='rear cap, dome: laced like a shoe over its five pairs', each_m=route(SHOE[0][::-1] + SHOE[1] + SHOE[0][-1:]), number=1),
           dict(where='rear cap, dome wall: diamond through the two eyes and the first pair of hooks', each_m=route(DIAMOND), number=1),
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
    a.add_patch(Polygon([(y + Y_EYE + 1.8, z + s * r * k) for y, r in pts], fc=GREY, ec='k', lw=0.6, **kw))


# ---- drawing 1: where
fig, ax = plt.subplots(figsize=(13, 9.6))
ax.add_patch(Wedge((205.1, ZMID), RB + (Z4 - Z3) / 2, -90, 90, width=2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Wedge((205.1, ZMID), RB + (Z4 - Z3) / 2, 90 - ANG_1, 90, width=2 * RB, fc=DARK, ec='none', zorder=1))
yn = np.linspace(P_NECK, 205.1, 30); ax.add_patch(Polygon(np.vstack([np.c_[yn, Z4 + mean_r([5])(yn)], np.c_[yn[::-1], Z4 - mean_r([13])(yn[::-1])]]), fc=BLUE, ec='none', zorder=1))
ax.add_patch(Rectangle((P_R3, Z3 - RB), 205.1 - P_R3, 2 * RB, fc=BLUE, ec='none', zorder=1))
ax.add_patch(Polygon([(Y_WOOL, Z4 + d_front / 2), (Y_WOOL + T_FRONT + T_BACK, Z4 + d_back / 2), (Y_WOOL + T_FRONT + T_BACK, Z4 - d_back / 2), (Y_WOOL, Z4 - d_front / 2)], fc=ORANGE, ec=RED, lw=1.5, zorder=3))
ax.plot([Y_WOOL + T_FRONT] * 2, [Z4 - d_mid / 2, Z4 + d_mid / 2], color=RED, lw=1.5, zorder=4)
ax.add_patch(Rectangle((Y_MAG0, Z4 - R_MAG), Y_MAG1 - Y_MAG0, 2 * R_MAG, fc='#b9bdc1', ec='k', lw=1, zorder=3))
ax.add_patch(Polygon([(Y_FLANGE, Z4 + 87.5), (Y_SEAT, Z4 + 87.5), (Y_SEAT, Z4 + 71), (Y_MAG0, Z4 + 56), (Y_MAG0, Z4 - 56), (Y_SEAT, Z4 - 71), (Y_SEAT, Z4 - 87.5), (Y_FLANGE, Z4 - 87.5)], fc='#dfe2e5', ec='k', lw=1, zorder=3))
for name, segs in SEC['segments'].items():
    for y0, z0, y1, z1 in segs:
        ax.plot([y0, y1], [z0, z1], color=RING if name == 'TL2_Ring' else GREY, lw=1.8 if name == 'TL2_Ring' else 1.0, zorder=4)
for s in (1, -1):                                    # the air's way past the cage
    side_hook(ax, Z4 + s * R_EYE, s, zorder=5)
    ax.add_patch(FancyArrowPatch((-70, Z4 + s * 76), (140, Z4 + s * 52), connectionstyle='arc3,rad=%.2f' % (-0.36 if s > 0 else 0.22), arrowstyle='-|>', mutation_scale=20, color='#1f6fb5', lw=2.4, zorder=6))
for ring in ('head_leg', 'body_leg', 'run3'):
    e = np.array(gate[ring]); ax.plot(e[:, 1], e[:, 2], 'o', color=GREEN, ms=7, zorder=6)
    ax.plot([e[:, 1].min(), e[:, 1].max()] if ring == 'run3' else e[[0, 1], 1], [e[:, 2].min(), e[:, 2].max()] if ring == 'run3' else e[[0, 1], 2], color=GREEN, lw=2, zorder=5)
e = np.array(nk); ax.plot(e[:, 1], e[:, 2], 'o', color=GREEN, ms=7, zorder=6); ax.plot([P_NECK] * 2, [e[:, 2].min(), e[:, 2].max()], color=GREEN, lw=2, zorder=5)
ax.plot([q[0][1] for q in DOME], [q[0][2] for q in DOME], '-s', color=GREEN, lw=2, ms=8, zorder=6)
ax.plot([q[1] for q in DIAMOND[:4]], [q[2] for q in DIAMOND[:4]], color=GREEN, lw=2, ls='--', zorder=6); ax.plot([q[1] for q in CROWN], [q[2] for q in CROWN], 'D', color=GREEN, ms=8, zorder=7)
ax.plot([Y_EYE] * 2, [Z4 - R_EYE, Z4 + R_EYE], color=GREEN, lw=2.4, zorder=6); ax.plot([Y_EYE] * 2, [Z4 - R_EYE, Z4 + R_EYE], 'o', color=GREEN, ms=7, zorder=7)


def note(text, xy, at, **k):
    ax.annotate(text, xy, at, fontsize=11, ha=k.pop('ha', 'left'), va='center', zorder=9, arrowprops=dict(arrowstyle='-', color='k', lw=0.9),
                bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#999999', lw=0.8))


note('driver', (-100, Z4 + 20), (-190, Z4 + 20), ha='right')
note('round the magnet: EMPTY', (-60, Z4 + 78), (-190, Z4 + 235), ha='right')
note('cage: rockwool in fleece, behind the driver,\non the ten hooks (three parcels)', (14, Z4 + 25), (-150, Z4 + 275))
note('green: thread through\nthe holes of the ten hooks', (Y_EYE, Z4 - 45), (-190, Z4 - 70), ha='right')
note('blue arrows: the air passes\nthe cage at its sides', (95, Z4 + 92), (190, Z4 + 235))
note('neck of the bulb: loose polyester, %d g,\nbehind a thread net on five hooks' % light[0]['grams_6_denier'], (182, Z4 + 60), (300, Z4 + 190))
note('dark blue: polyester, packed denser,\n%d g between the joint and the first\npair of dome hooks' % light[1]['grams_6_denier'], (262, Z4 + 20), (430, Z4 + 120))
note('light blue: polyester, loose, %d g' % (light[2]['grams_6_denier'] + light[3]['grams_6_denier']), (345, ZMID - 70), (430, ZMID - 85))
note('dashed: one thread through the two eyes on\nthe outer wall; the filling is packed round it', (CROWN[1][1], CROWN[1][2]), (430, ZMID + 30))
note('thread nets in both legs of the cap', (240, Z3 + 20), (430, Z3 - 55))
note('dome: one thread, laced crosswise\nover five pairs of hooks', (302, ZMID), (430, ZMID - 30))
note('run 3: the fill ends at this net;\nno fill beyond it', (161, Z3 - 30), (-190, Z3 - 45), ha='right')
note('both lower bends and the wide\nduct to the mouth: EMPTY', (110, 120), (250, 130))
note('purple: the ring, lying on the driver\'s\nframe; close-up bottom left', (-128, Z4 + 88), (-190, Z4 + 150), ha='right')
ax.set_xlim(-440, 700); ax.set_ylim(-15, 775); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('Where the absorbing material goes (speaker cut in half, front on the left)', fontsize=14, loc='left')
fig.tight_layout()
# close-up, cut through the axis and one of the eight screws (section.json 'rim'): what holds the driver, and what covers it
ai = fig.add_axes((0.005, 0.01, 0.29, 0.32)); ai.set_anchor('SW')
for name, fc, ec, z in (('TL2_Head', '#eceef0', GREY, 2), ('TL2_Ring', '#e6d6f0', RING, 4)):
    for loop in SEC['rim']['loops'][name]:
        ai.add_patch(Polygon(loop, fc=fc, ec=ec, lw=1.8 if name == 'TL2_Ring' else 1.1, zorder=z))
ai.add_patch(Polygon([(Y_FLANGE, 87.5), (Y_SEAT, 87.5), (Y_SEAT, 71), (Y_FLANGE, 71)], fc='#c9cdd2', ec='k', lw=1, zorder=3))
sr, sh = es.SCREW['d'] / 2, es.SCREW['h']               # button head on the frame's front, shank through the frame
ai.add_patch(Polygon([(Y_FLANGE - sh * math.sqrt(max(0.0, 1 - (t / sr) ** 2)), es.HOLE_PCR + t) for t in np.linspace(-sr, sr, 25)], fc='#6f757b', ec='k', lw=0.8, zorder=3.5))
ai.add_patch(Rectangle((Y_FLANGE, es.HOLE_PCR - 2.0), Y_SEAT - Y_FLANGE, 4.0, fc='#6f757b', ec='k', lw=0.8, zorder=3.5))
for text, xy, at, k in (('ring', (-126.5, 89.0), (-147.0, 91.0), {}), ('screw head, under a\npocket in the ring', (Y_FLANGE - 1.1, es.HOLE_PCR), (-149.0, 75.0), {}),
                        ("driver's frame", (-119.5, 73.0), (-119.0, 64.0), dict(ha='center'))):
    ai.annotate(text, xy, at, fontsize=9.5, va='center', zorder=9, arrowprops=dict(arrowstyle='-', color='k', lw=0.7), **k)
ai.text(-117.0, 99.0, 'head', fontsize=10, color=GREY, va='center', zorder=9)
ai.text(0.03, 0.97, 'Close-up through\none of the eight\nscrews', transform=ai.transAxes, fontsize=10.5, va='top', zorder=9)
ai.set_xlim(-150, -104); ai.set_ylim(60, 106); ai.set_aspect('equal'); ai.set_xticks([]); ai.set_yticks([])
fig.savefig(os.path.join(OUT, 'padding_1_where.png'), dpi=110); plt.close(fig)

# ---- drawing 2: hooks and threads
fig, axs = plt.subplots(2, 3, figsize=(19.5, 13.2))


def frame(a, title, r=RB, lim=130):
    a.add_patch(Circle((0, 0), r, fc='#f3f5f7', ec=GREY, lw=2)); a.set_xlim(-lim, lim); a.set_ylim(-lim - 8, lim); a.set_aspect('equal'); a.axis('off'); a.set_title(title, fontsize=12.5)


def lace(a, pts, order, out=18):
    q = [pts[i] for i in order]
    a.plot([p[0] for p in q], [p[1] for p in q], color=GREEN, lw=2.2, zorder=4)
    a.plot([p[0] for p in pts], [p[1] for p in pts], 'o', color='white', mec=GREEN, mew=2, ms=11, zorder=5)
    for step, i in enumerate(order[:-1]):
        p = np.array(pts[i]); a.text(*(p * (1 + out / np.linalg.norm(p))), str(step + 1), ha='center', va='center', fontsize=12, fontweight='bold', zorder=6)


R_AT = float(bulb(Y_EYE)); R_AIR = (R_AT + d_front / 2) / 2
a = axs[0][0]; frame(a, 'A. Cage, seen from the driver opening:\none thread through the holes of all ten hooks', R_AT, 150)
a.add_patch(Circle((0, 0), d_front / 2, fc=ORANGE, ec=RED, lw=1.2, alpha=0.55))
a.plot([0, 0], [-d_front / 2, d_front / 2], color=RED, lw=1.5); a.text(0, 0, 'rockwool in fleece,\ntwo halves', ha='center', va='center', fontsize=11, zorder=6, bbox=dict(boxstyle='round,pad=0.2', fc='#ecc9a0', ec='none'))
for t in (20, 90, 160, 270):
    a.text(R_AIR * math.cos(math.radians(t)), R_AIR * math.sin(math.radians(t)), 'air', ha='center', va='center', fontsize=12, color='#1f6fb5', fontweight='bold')
lace(a, [(p[0] * 1.0, p[2] - Z4) for p in hook], STAR, 17)
a.text(0, -155, 'numbers: the order of the thread; knot the ends at 1', ha='center', fontsize=10.5)
a = axs[0][1]; a.set_title('B. One of the ten cage hooks, from the side', fontsize=12.5)
slope = (R_RIM - 2) / (Y_TIP - Y_RIM)
DY, DR = Y_EYE + 1.8, R_EYE - 66.6                    # the drawing was laid out round an eye at Y -1.8, radius 66.6
a.add_patch(Polygon([(Y_WOOL, 40 + DR), (Y_WOOL, cone(Y_WOOL)), (Y_WOOL + (cone(Y_WOOL) - 40 - DR) / slope, 40 + DR)], fc=ORANGE, ec=RED, lw=2, alpha=0.75))
yb = np.array([-14.0, 33.0]) + DY; a.add_patch(Polygon(np.vstack([np.c_[yb, cone(yb)], np.c_[yb[::-1], cone(yb[::-1]) + 3.8]]), fc='#b9b09a', ec='k', lw=0.8))
side_hook(a, R_EYE, 1, zorder=5)
a.add_patch(Polygon([(Y_EYE - 2.2, R_EYE), (Y_EYE, R_EYE + 2), (Y_EYE + 2.2, R_EYE), (Y_EYE, R_EYE - 2)], fc='white', ec='k', lw=0.6, zorder=6))
a.add_patch(Circle((Y_EYE, R_EYE), 0.9, fc=GREEN, ec='k', lw=0.6, zorder=7)); a.plot([Y_EYE, Y_EYE], [R_EYE, 40 + DR], color=GREEN, lw=3, zorder=6)
for text, xy, at in (('thread through the hole,\nthen across the front', (Y_EYE, 50 + DR), (-27 + DY, 48 + DR)), ('hook: its point comes\nout through the fleece', (-5 + DY, R_EYE), (-27 + DY, 67 + DR)),
                     ('rockwool in fleece,\npushed onto the hooks', (12 + DY, 52 + DR), (20 + DY, 44 + DR)), ('bar of the cage', (-8 + DY, cone(-8 + DY) + 2), (4 + DY, 88 + DR))):
    a.annotate(text, xy, at, fontsize=10.5, va='center', arrowprops=dict(arrowstyle='-', lw=0.9), bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#999999', lw=0.8), zorder=9)
a.text(17 + DY, 72 + DR, 'the air passes\non this side', color='#1f6fb5', fontweight='bold', fontsize=11); a.text(-28 + DY, 86 + DR, '← driver', fontsize=12, fontweight='bold'); a.set_xlim(-29 + DY, 41 + DY); a.set_ylim(38 + DR, 95 + DR); a.set_aspect('equal'); a.axis('off')
a = axs[1][0]; frame(a, 'C. Rear cap, seen from its joint face: both legs,\nand the lacing over the dome behind them', 0.1, 205)
for leg, zc in (('head_leg', Z4), ('body_leg', Z3)):
    a.add_patch(Circle((0, zc - ZMID), RB, fc='#f3f5f7', ec=GREY, lw=2))
    e = [np.array((q[0], q[2] - ZMID)) for q in gate[leg]]; q = ring4(e); a.plot([v[0] for v in q], [v[1] for v in q], color=GREEN, lw=2.2); a.plot([v[0] for v in e], [v[1] for v in e], 'o', color='white', mec=GREEN, mew=2, ms=10)
for end in SHOE:
    a.plot([q[0] for q in end], [q[2] - ZMID for q in end], color=RED, lw=1.8, ls='--', zorder=6)
for pair in (DOME[0], DOME[-1]):
    a.plot([q[0] for q in pair], [q[2] - ZMID for q in pair], color=RED, lw=1.8, ls='--', zorder=6)
a.plot([q[0] for p in DOME for q in p], [q[2] - ZMID for p in DOME for q in p], 's', color='white', mec=RED, mew=2, ms=9, zorder=7)
a.plot([q[0] for q in DIAMOND], [q[2] - ZMID for q in DIAMOND], color='#1f6fb5', lw=2.2, ls=':', zorder=8); a.plot([q[0] for q in CROWN], [q[2] - ZMID for q in CROWN], 'D', color='white', mec='#1f6fb5', mew=2, ms=9, zorder=9)
a.text(0, -208, 'red dashes: dome, laced like a shoe (first); blue dots: diamond\nthrough the two eyes on the outer wall (second); green: leg nets (last)', ha='center', va='top', fontsize=10.5)
a = axs[1][1]; frame(a, 'D. Run 3 in the body, seen from the joint face:\nsix eyes, 44 mm inside the pipe')
lace(a, [(-q[0], q[2] - Z3) for q in r3], (0, 3, 4, 1, 2, 5, 0)); a.text(0, -128, 'lace this net before the fill goes in', ha='center', fontsize=10.5)
a = axs[0][2]; frame(a, 'E. Neck of the bulb, seen from the rear joint:\nfive eyes, %d mm inside the opening' % round(204.9 - P_NECK), float(bulb(P_NECK)), 130)
a.add_patch(Circle((0, 0), RB, fc='none', ec=GREY, lw=1.2, ls='--')); lace(a, [(-q[0], q[2] - Z4) for q in nk], PENTA, 24)
a.text(0, -134, 'lace this net first, then put the filling on it (dashed: the joint opening)', ha='center', fontsize=10.5)
a = axs[1][2]; a.set_title('F. How a fin holds the filling (neck of the bulb,\nfrom the side; the other fins point into their filling)', fontsize=12.5)
a.add_patch(Rectangle((26, 0), 36, 34, fc=BLUE, ec='none')); a.add_patch(Rectangle((0, -5), 62, 5, fc='#b9b09a', ec='k', lw=0.8))
a.add_patch(Polygon([(40, 0), (17.5, 15), (13.5, 15), (9.5, 9.5), (14.5, 11), (12, 0)], fc=GREY, ec='k', lw=0.9)); a.add_patch(Polygon([(23, 6), (20, 3.5), (17, 6), (20, 8.5)], fc='white', ec='k', lw=0.8))
a.add_patch(Circle((20, 6), 1.1, fc=GREEN, ec='k', lw=0.6)); a.plot([20, 20], [6, 34], color=GREEN, lw=3)
for text, xy, at in (('thread through the eye,\nacross to the next fin', (20, 24), (1, 30)), ('ramp: the filling\nslides in over it', (30, 7), (36, 22)), ('hook: catches\nthe filling', (11, 11), (-6, 16))):
    a.annotate(text, xy, at, fontsize=10.5, va='center', arrowprops=dict(arrowstyle='-', lw=0.9), bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#999999', lw=0.8), zorder=9)
a.text(-6, -11, '← driver', fontsize=12, fontweight='bold'); a.text(62, -11, 'rear joint →', fontsize=12, fontweight='bold', ha='right'); a.set_xlim(-8, 64); a.set_ylim(-14, 42); a.set_aspect('equal'); a.axis('off')
fig.tight_layout(h_pad=2); fig.savefig(os.path.join(OUT, 'padding_2_threads.png'), dpi=105); plt.close(fig)

# ---- drawing 3: cut pattern
fig, axs = plt.subplots(1, 2, figsize=(15, 7.2), gridspec_kw=dict(width_ratios=(1, 1.35)))
a = axs[0]; a.set_title('Rockwool for one speaker, two layers,\nboth from a %d mm slab' % T_FRONT, fontsize=13, loc='left')
z0, r0 = 190, d_front / 2
a.add_patch(Circle((0, z0), r0, fc=ORANGE, ec=RED, lw=1.5, alpha=0.75)); a.add_patch(Circle((0, z0), d_mid / 2, fc='none', ec=RED, lw=1.2, ls='--'))
a.plot([0, 0], [z0 - r0 - 8, z0 + r0 + 8], color='k', lw=2); a.text(0, z0 + r0 + 12, 'cut the front layer here', ha='center', va='bottom')
for q in (-1, 1):
    a.text(q * r0 * 0.73, z0, 'half', ha='center', va='center')
y0 = -45
for d0, d1, t, name in ((d_front, d_mid, T_FRONT, 'front layer, %d thick,\ntwo halves' % T_FRONT), (d_mid, d_back, T_BACK, 'back cone, %d thick, whole' % T_BACK)):
    a.add_patch(Polygon([(-d0 / 2, y0), (d0 / 2, y0), (d1 / 2, y0 + t), (-d1 / 2, y0 + t)], fc=ORANGE, ec=RED, lw=1.5, alpha=0.75))
    a.text(0 if d0 == d_front else 36, y0 + t / 2, name, ha='center' if d0 == d_front else 'left', va='center'); y0 += t
a.text(0, -55, 'Ø%d in front, Ø%d where the layers meet, Ø%d behind\n(above: front layer from the front; below: both from the side)' % (round(d_front), round(d_mid), round(d_back)), ha='center', va='top')
a.set_xlim(-150, 150); a.set_ylim(-95, 312); a.set_aspect('equal'); a.axis('off')
a = axs[1]; w, h = fleece['piece_for_one_speaker_mm'][1], fleece['piece_for_one_speaker_mm'][0]
a.set_title('Fleece for one speaker, from a piece %.2f × %.2f m' % (h / 1000, w / 1000), fontsize=13, loc='left')
a.add_patch(Rectangle((0, 0), w, h, fc='#eef2ee', ec='k', lw=1.5))
for cx, d, name in ((5 + D_HALF / 2, D_HALF, 'half of the\nfront layer'), (10 + 1.5 * D_HALF, D_HALF, 'half of the\nfront layer'), (15 + 2 * D_HALF + D_BACK / 2, D_BACK, 'back\ncone')):
    c = (cx, h / 2); a.add_patch(Circle(c, d / 2, fc='#cfdccf', ec=GREEN, lw=1.8)); a.add_patch(Circle(c, d / 2 - 10, fc='none', ec=GREEN, lw=1.4, ls='--'))
    if d == D_HALF:
        a.add_patch(Wedge((cx - G * d_mid / 2, h / 2), d_mid / 2, -90, 90, fc=ORANGE, ec=RED, lw=1.2))
    else:
        a.add_patch(Circle(c, d_back / 2, fc=ORANGE, ec=RED, lw=1.2))
    a.text(cx, h / 2 + 0.30 * d, 'Ø%d' % d, ha='center', va='center', fontsize=12); a.text(cx, h / 2 - 0.27 * d, name, ha='center', va='center')
a.text(w / 2, -30, 'orange: the narrow end of the rockwool stands here\ndashed: drawstring, 10 mm from the edge; pull it shut in the middle of the wide face', ha='center', va='top')
a.set_xlim(-15, w + 15); a.set_ylim(-150, h + 15); a.set_aspect('equal'); a.axis('off')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'padding_3_cut.png'), dpi=105); plt.close(fig)
