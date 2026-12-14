"""ornament_letters.py - the outlines of the name on the base, written to ornament_letters.json for build_tl_v2.py.

Run in the system Python (needs fonttools and shapely, and the font on this PC):
  python analysis/ornament_letters.py [NAME] [font file]

Only needed to change the name or the font: the outlines of the name in use are in the repository, so the model builds
without the font. The outlines are in millimetres, at their final size, centred on (0, 0). The letters are made a little
bolder, by GROW on every side: a 0.4 mm nozzle would close the font's thinnest strokes. (Thickening only the thin strokes
was tried: it left steps where they meet the stems.)

Prior art checked: fontTools reads the font, shapely does the geometry. Blender's own text object was not used: it needs the
font file on every PC that builds the model.
"""
import json, os, sys
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from shapely.affinity import affine_transform
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'GRAF'
FONT = sys.argv[2] if len(sys.argv) > 2 else 'C:/Windows/Fonts/times.ttf'          # Times New Roman, regular
WIDTH = 51.4            # mm, the whole name
TRACK = 0.03            # extra space between letters, in em
MIN_GAP = 0.9           # mm between two letters, at least: a thinner strip of plastic between the grooves would not print
GROW = 0.17             # mm, added on every side: the thinnest strokes, 0.4 mm wide at this size, come to about 0.75


def outline(font, ch, x):
    """one glyph, moved by x (font units), as a shapely polygon with its holes"""
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[font.getBestCmap()[ord(ch)]].draw(pen)
    rings, pts = [], []
    for op, a in pen.value:
        if op == 'moveTo':
            pts = [a[0]]
        elif op == 'lineTo':
            pts.append(a[0])
        elif op == 'qCurveTo':                      # TrueType: points between two off-curve points are implied
            p0 = pts[-1]
            for i in range(len(a) - 1):
                c = a[i]
                e = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                for t in np.linspace(0, 1, 7)[1:]:
                    pts.append(tuple((1 - t) ** 2 * p0[k] + 2 * t * (1 - t) * c[k] + t * t * e[k] for k in (0, 1)))
                p0 = e
        elif op == 'closePath':
            rings.append(Polygon([(q[0] + x, q[1]) for q in pts]).buffer(0))
        else:
            raise SystemExit('font with cubic curves: not handled')
    shape = rings[0]
    for r in rings[1:]:
        shape = shape.symmetric_difference(r)
    return shape


def thinner_than(p, w):
    """share of the area in strokes thinner than w, in percent: what an opening with a disc of diameter w removes"""
    return 100 * p.difference(p.buffer(-w / 2).buffer(w / 2 * 1.02)).area / p.area


font = TTFont(FONT)
upm = font['head'].unitsPerEm
k = WIDTH / (2.7 * upm)                       # mm per font unit: a first guess, then as it comes out
for _ in range(4):
    x, glyphs = 0.0, []
    for ch in NAME:
        g = outline(font, ch, x)
        if glyphs:
            while g.distance(glyphs[-1]) < (MIN_GAP + 2 * GROW) / k:
                x += 0.002 * upm
                g = outline(font, ch, x)
        glyphs.append(g)
        x += font.getGlyphSet()[font.getBestCmap()[ord(ch)]].width + TRACK * upm
    b = unary_union(glyphs).bounds
    k = (WIDTH - 2 * GROW) / (b[2] - b[0])
polys = []
for g in glyphs:
    g = affine_transform(g, (k, 0, 0, k, -k * (b[0] + b[2]) / 2, -k * (b[1] + b[3]) / 2))
    t = g.buffer(GROW, join_style='mitre', mitre_limit=2.0).simplify(0.01)
    print('strokes thinner than 0.5 / 0.7 mm: %.1f / %.1f %% of the area -> %.1f / %.1f %%' % (
        thinner_than(g, 0.5), thinner_than(g, 0.7), thinner_than(t, 0.5), thinner_than(t, 0.7)))
    for p in getattr(t, 'geoms', [t]):
        polys.append([[[round(c, 3) for c in q] for q in r.coords[:-1]] for r in [p.exterior] + list(p.interiors)])
json.dump(dict(name=NAME, font=font['name'].getDebugName(4), width_mm=WIDTH, height_mm=round(k * (b[3] - b[1]) + 2 * GROW, 2),
               grown_mm=GROW, polygons=polys), open(os.path.join(HERE, 'ornament_letters.json'), 'w'))
print(NAME, font['name'].getDebugName(4), 'height %.1f mm, %d points' % (k * (b[3] - b[1]) + 2 * GROW, sum(len(r) for p in polys for r in p)))
