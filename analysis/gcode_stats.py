"""Read a PrusaSlicer G-code file (relative E) and report, per extrusion type, how much plastic it uses and where.

usage: python analysis/gcode_stats.py file.gcode out_prefix [z1,z2,...]
Writes out_prefix.json (numbers), out_prefix.npz (sampled points), out_prefix_sections.png (layers at the given
heights) and out_prefix_side.png (side views with supports, bridges and overhanging walls marked).

How the files in analysis/slicer_check/ were made (PrusaSlicer 2.9.7, console program):
  prusa-slicer-console --load analysis/slicer_check/base.ini --load analysis/slicer_check/<part>.ini \
      --export-gcode --output <part>.gcode print_tl_v2/TL2_<Part>.stl
then this script on each G-code file. The G-code files themselves (180-450 MB each) are not kept.

Prior art checked: PrusaSlicer's own preview shows the same thing by eye, and its log gives per-feature totals
(used here as the cross-check). Home-made because the question is where the supports touch, as numbers and as
pictures that can be made without a screen; a few lines of parsing, no slicing logic.
"""
import json
import math
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

path, prefix = sys.argv[1], sys.argv[2]
want_z = [float(v) for v in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
FIL_AREA = math.pi * (1.75 / 2) ** 2

# first pass over the tail for the slicer's own totals
summary = {}
with open(path, 'rb') as fh:
    fh.seek(0, 2); size = fh.tell(); fh.seek(max(0, size - 200000))
    for line in fh.read().decode('utf-8', 'replace').splitlines():
        for key in ('filament used [mm]', 'filament used [cm3]', 'total filament used [g]', 'filament used [g]',
                    'estimated printing time (normal mode)'):
            if line.startswith('; ' + key):
                summary[key] = line.split('=', 1)[1].strip()

e_by_type, n_by_type, zr = {}, {}, {}
box = {}
samples = {}                       # type -> list of (x, y, z)
sections = {}                      # z -> list of (x0, y0, x1, y1, type)
x = y = z = 0.0
typ = 'Custom'
layer_z = []
SAMPLE = {'Support material': 4, 'Support material interface': 4, 'Overhang perimeter': 2, 'Bridge infill': 4,
          'External perimeter': 40, 'Skirt/Brim': 20}
count = {}
cur_section = None
with open(path, 'r', encoding='utf-8', errors='replace') as fh:
    for line in fh:
        c = line[0]
        if c == ';':
            if line.startswith(';TYPE:'):
                typ = line[6:].strip()
            elif line.startswith(';Z:'):
                z = float(line[3:]); layer_z.append(z)
                cur_section = None
                if want_z is not None:
                    for wz in want_z:
                        if abs(z - wz) < 0.101 and wz not in sections:
                            sections[wz] = []; cur_section = sections[wz]; break
            continue
        if c != 'G' or line[1] != '1' or line[2] != ' ':
            continue
        nx, ny, e = x, y, 0.0
        for tok in line.split(';', 1)[0].split()[1:]:
            k = tok[0]
            if k == 'X':
                nx = float(tok[1:])
            elif k == 'Y':
                ny = float(tok[1:])
            elif k == 'Z':
                z = float(tok[1:])
            elif k == 'E':
                e = float(tok[1:])
        if e > 0.0 and (nx != x or ny != y):
            e_by_type[typ] = e_by_type.get(typ, 0.0) + e
            n_by_type[typ] = n_by_type.get(typ, 0) + 1
            r = zr.get(typ)
            if r is None:
                zr[typ] = [z, z]; box[typ] = [nx, nx, ny, ny]
            else:
                if z < r[0]: r[0] = z
                if z > r[1]: r[1] = z
                b = box[typ]
                if nx < b[0]: b[0] = nx
                if nx > b[1]: b[1] = nx
                if ny < b[2]: b[2] = ny
                if ny > b[3]: b[3] = ny
            step = SAMPLE.get(typ)
            if step:
                k = count.get(typ, 0) + 1; count[typ] = k
                if k % step == 0:
                    samples.setdefault(typ, []).append((0.5 * (x + nx), 0.5 * (y + ny), z, e))
            if cur_section is not None:
                cur_section.append((x, y, nx, ny, typ))
        x, y = nx, ny

cm3 = {t: round(v * FIL_AREA / 1000.0, 2) for t, v in e_by_type.items()}
out = {'file': path, 'slicer_totals': summary, 'layers': len(layer_z), 'top_z': max(layer_z) if layer_z else None,
       'cm3_by_type': dict(sorted(cm3.items(), key=lambda kv: -kv[1])), 'cm3_total': round(sum(cm3.values()), 1),
       'z_range_by_type': {t: [round(a, 2), round(b, 2)] for t, (a, b) in zr.items()},
       'xy_box_by_type': {t: [round(v, 1) for v in b] for t, b in box.items()}}

# supports: plastic by height band
sup = [p for t in ('Support material', 'Support material interface') for p in samples.get(t, [])]
if sup:
    a = np.array(sup)
    bands = {}
    for lo in range(0, int(a[:, 2].max()) + 50, 50):
        m = (a[:, 2] >= lo) & (a[:, 2] < lo + 50)
        if m.any():
            bands['%d-%d' % (lo, lo + 50)] = round(float(a[m, 3].sum()) * 4 * FIL_AREA / 1000.0, 2)
    out['support_cm3_by_height_band'] = bands
json.dump(out, open(prefix + '.json', 'w'), indent=1)
np.savez_compressed(prefix + '.npz', **{t.replace(' ', '_').replace('/', '_'): np.array(v) for t, v in samples.items() if v})
print(json.dumps(out, indent=1))

COL = {'External perimeter': '#b0b0b0', 'Perimeter': '#d8d8d8', 'Overhang perimeter': '#1f5fd0', 'Internal infill': '#f0d9a8',
       'Solid infill': '#e7c6e0', 'Top solid infill': '#e7c6e0', 'Bridge infill': '#e08a00', 'Support material': '#0a8f3c',
       'Support material interface': '#0a8f3c', 'Skirt/Brim': '#7fd0d0', 'Gap fill': '#d8d8d8'}
ORDER = ['Internal infill', 'Solid infill', 'Top solid infill', 'Perimeter', 'Gap fill', 'External perimeter', 'Skirt/Brim',
         'Bridge infill', 'Overhang perimeter', 'Support material', 'Support material interface']
if sections:
    from matplotlib.collections import LineCollection
    zs = sorted(sections)
    cols = min(4, len(zs)); rows = int(math.ceil(len(zs) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(5.2 * cols, 5.2 * rows), squeeze=False)
    for ax in axes.ravel():
        ax.set_axis_off()
    for ax, wz in zip(axes.ravel(), zs):
        ax.set_axis_on()
        seg = sections[wz]
        for t in ORDER:
            s = [((a, b), (c2, d)) for a, b, c2, d, tt in seg if tt == t]
            if s:
                big = t in ('Support material', 'Support material interface', 'Bridge infill', 'Overhang perimeter')
                ax.add_collection(LineCollection(s, colors=COL.get(t, '#888888'), linewidths=1.1 if big else 0.35))
        ax.set_xlim(0, 420); ax.set_ylim(0, 420); ax.set_aspect('equal')
        ax.set_title('layer at %.1f mm above the bed' % wz, fontsize=10)
        ax.tick_params(labelsize=7)
    fig.suptitle('green = support, orange = bridge, blue = overhanging wall, grey = walls, sand = infill', fontsize=10)
    fig.tight_layout(); fig.savefig(prefix + '_sections.png', dpi=95); plt.close(fig)

ext = np.array(samples.get('External perimeter', [(0, 0, 0, 0)]))
fig, axes = plt.subplots(1, 2, figsize=(13, 7.5))
for ax, (i, name) in zip(axes, ((0, 'bed X (mm)'), (1, 'bed Y (mm)'))):
    ax.scatter(ext[:, i], ext[:, 2], s=0.15, c='#b8b8b8', linewidths=0)
    for t, col in (('Bridge infill', '#e08a00'), ('Overhang perimeter', '#1f5fd0'), ('Support material', '#0a8f3c'),
                   ('Support material interface', '#0a8f3c')):
        if samples.get(t):
            a = np.array(samples[t]); ax.scatter(a[:, i], a[:, 2], s=0.5, c=col, linewidths=0)
    ax.set_xlabel(name); ax.set_ylabel('height above the bed (mm)'); ax.set_aspect('equal'); ax.set_xlim(0, 420)
fig.suptitle('side views: grey = outer walls, green = support, orange = bridge, blue = overhanging wall', fontsize=10)
fig.tight_layout(); fig.savefig(prefix + '_side.png', dpi=95); plt.close(fig)
