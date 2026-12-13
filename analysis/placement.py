"""placement.py - how high the speaker should stand for adults sitting in an armchair, and how far to turn it.

Run after analysis/section_outline.py:  python analysis/placement.py
Writes analysis/placement/placement.json and docs/images/placement.png.

Ear height: sitting eye height, 50th percentile, men 31.65 in, women 29.45 in (Ergonomics Center, NC State University,
anthropometry summary tables), minus 25 mm from eye to ear, plus a cushion 0.40 m above the floor when sat on, minus
70 mm for leaning back. The last three are assumptions; measuring your own ear height replaces all of it.
Angle: analysis/waveguide_gain.py and tl_v2_acoustic.py show that the sound is nearly the same from 0 to 20 degrees beside the axis, best at 10 to 15. So 15 is the aim. Height and turn add up to one
angle between the axis and the ear: cos(angle) = cos(height) x cos(turn away from you).
"""
import json, math, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'analysis', 'placement'); os.makedirs(OUT, exist_ok=True)
REP = json.load(open(os.path.join(HERE, 'tl_v2_report.json'), encoding='utf-8'))
SEC = json.load(open(os.path.join(HERE, 'analysis', 'padding', 'section.json')))
AXIS = REP['params']['Z4'] / 1000 + 0.003            # driver axis above the surface the pads stand on
ear = {k: 0.40 + v * 0.0254 - 0.025 - 0.070 for k, v in {'woman, 5th percentile': 27.48, 'woman, average': 29.45, 'man, average': 31.65, 'man, 95th percentile': 33.86}.items()}
EAR = round((ear['woman, average'] + ear['man, average']) / 2, 2)
DIST = (2.0, 2.5, 3.0, 3.5)
up = lambda top, d: math.degrees(math.atan((EAR - AXIS - top) / d))
SEAT = 15.0                                          # degrees between the driver's axis and the ear
side = lambda top, d: math.degrees(math.acos(min(1.0, math.cos(math.radians(SEAT)) / math.cos(math.radians(up(top, d))))))     # of these, beside it: what the height does not give
rows = [dict(top_cm=round(t * 100), ear_above_axis_deg={str(d): round(up(t, d), 1) for d in DIST},
             axis_passes_the_ear_by_deg={str(d): round(side(t, d)) for d in DIST}, inward_turn_in_an_equal_triangle_deg={str(d): round(30 - side(t, d)) for d in DIST}) for t in (0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)]
json.dump(dict(driver_axis_m=round(AXIS, 3), ear_height_m={k: round(v, 2) for k, v in ear.items()}, ear_used_m=EAR, level_stand_m=round(EAR - AXIS, 2), table=rows),
          open(os.path.join(OUT, 'placement.json'), 'w'), indent=1)
print(json.dumps(json.load(open(os.path.join(OUT, 'placement.json')))))

TOP = 0.55; D = 2.7
fig, axs = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw=dict(width_ratios=(1.75, 1)))
a = axs[0]; a.set_title('Side view: driver level with the ears', loc='left', fontsize=13)
x0 = 0.30
for segs in SEC['segments'].values():
    for y0, z0, y1, z1 in segs:
        a.plot([x0 - (y0 + 187) / 1000, x0 - (y1 + 187) / 1000], [TOP + z0 / 1000 + 0.003, TOP + z1 / 1000 + 0.003], color='#42505c', lw=1)
a.add_patch(Rectangle((x0 - 0.56, 0), 0.56, TOP, fc='#e3ddd2', ec='#6b6253')); a.text(x0 - 0.28, TOP / 2, 'furniture\nor stand\n50–65 cm', ha='center', va='center', fontsize=11)
xe = x0 + D; a.plot([-0.8, xe + 0.75], [0, 0], color='k', lw=1.5)
for r in ((xe - 0.42, 0.10, 0.62, 0.30), (xe + 0.14, 0.10, 0.16, 0.85)):
    a.add_patch(Rectangle(r[:2], r[2], r[3], fc='#cfd8e3', ec='#6a7889'))
a.plot([xe + 0.08, xe + 0.02], [0.45, 0.93], color='#8a6f5a', lw=16, solid_capstyle='round'); a.plot([xe + 0.06, xe - 0.42, xe - 0.46], [0.47, 0.50, 0.05], color='#8a6f5a', lw=11, solid_capstyle='round')
a.add_patch(Circle((xe, EAR + 0.02), 0.10, fc='#d9b79b', ec='#8a6f5a')); a.plot(xe + 0.01, EAR, 'o', color='#c0392b', ms=6)
a.plot([x0, xe], [TOP + AXIS, EAR], color='#2e7d4f', lw=1.8, ls='--')
a.annotate('', (xe + 0.48, 0), (xe + 0.48, EAR), arrowprops=dict(arrowstyle='<->')); a.text(xe + 0.51, EAR / 2, 'ear\n%.2f m' % EAR, va='center', fontsize=11)
a.annotate('', (-0.50, TOP), (-0.50, TOP + AXIS), arrowprops=dict(arrowstyle='<->')); a.text(-0.53, TOP + AXIS / 2, '%.2f m' % AXIS, va='center', ha='right', fontsize=11)
a.text((x0 + xe) / 2, 1.14, 'sitting distance 2–3.5 m', ha='center', fontsize=11)
a.set_xlim(-0.95, xe + 0.85); a.set_ylim(-0.08, 1.45); a.set_aspect('equal'); a.axis('off')
a = axs[1]; a.set_title('From above: turn it half way towards you', loc='left', fontsize=13)
B = 2.2; y = math.sqrt(D ** 2 - (B / 2) ** 2)
for s in (-1, 1):
    full = math.atan((B / 2) / y); h = full - math.radians(SEAT); px = s * B / 2
    c, n = (-s * math.sin(h), -math.cos(h)), (math.cos(h), -s * math.sin(h))
    q = [(px + n[0] * u + c[0] * v, n[1] * u + c[1] * v) for u, v in ((-.17, -.03), (-.12, 0), (.12, 0), (.17, -.03), (.19, -.03), (.13, -.12), (.165, -.22), (.12, -.39), (.18, -.39), (.18, -.50), (.10, -.58), (-.10, -.58), (-.18, -.50), (-.18, -.39), (-.12, -.39), (-.165, -.22), (-.13, -.12), (-.19, -.03))]
    a.fill([p[0] for p in q], [p[1] for p in q], fc='#b8c4ce', ec='#42505c')
    a.plot([px, 0], [0, -y], color='#2e7d4f', lw=1.5, ls='--'); a.plot([px, px + c[0] * 2.9], [0, c[1] * 2.9], color='#c0392b', lw=1.5)
a.add_patch(Circle((0, -y), 0.10, fc='#d9b79b', ec='#8a6f5a')); a.plot([-1.75, 1.75], [1.15, 1.15], color='k', lw=4)
a.annotate('', (-B / 2, 0.63), (-B / 2, 1.13), arrowprops=dict(arrowstyle='<->')); a.text(-B / 2 + 0.08, 0.88, 'at least 0.5 m to any wall', va='center', fontsize=10.5)
a.text(0, -3.05, 'red: where the speaker points; green: line to your ear;\nabout 15° between them (0–20° will do)', ha='center', va='top', fontsize=11)
a.set_xlim(-1.9, 1.9); a.set_ylim(-3.45, 1.3); a.set_aspect('equal'); a.axis('off')
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'docs', 'images', 'placement.png'), dpi=105)
