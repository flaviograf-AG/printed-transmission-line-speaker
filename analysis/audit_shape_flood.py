"""Leak test for the shape audit (system Python: numpy + scipy). Called by analysis/audit_shape.py.

Input (in the folder given as the only argument): solid.npy (packed bits of the 1 mm voxel grid, the three parts
plus plugs in the mouth, the driver opening and the cable pipes) and meta.json (shape, origin, seeds).
Output: flood.json in the same folder.

Method (CFD-mesher leak tracking): label the empty voxels into connected components (scipy.ndimage.label, faces
touching). The outside is the component of a grid corner. Every seed placed in the line (run 1, 2, 3, cap, bulb) must
be in one component (else the line is blocked) and that component must not be the outside (else it leaks). Every
other empty component is a sealed pocket and is listed (the two gasket grooves are expected: the cap's face closes
them against the collars). A leak is located by growing the line's component inside a closed copy of the solid.
"""
import json, os, sys
import numpy as np
from scipy import ndimage

D = sys.argv[1]
meta = json.load(open(os.path.join(D, 'meta.json')))
shape, lo, vox = tuple(meta['shape']), np.array(meta['lo']), meta['vox']
solid = np.unpackbits(np.load(os.path.join(D, 'solid.npy')), count=int(np.prod(shape))).astype(bool).reshape(shape)
empty = ~solid
lab, n = ndimage.label(empty)
outside = lab[0, 0, 0]
seeds = {}
for name, ijk in meta['seeds'].items():
    i, j, k = ijk
    seeds[name] = int(lab[i, j, k])
inside_labels = sorted(set(v for v in seeds.values() if v != 0))
sizes = np.bincount(lab.ravel())


OBJS = ndimage.find_objects(lab)


def box(L):
    sl = OBJS[L - 1]
    a = np.array([q.start for q in sl]); b = np.array([q.stop for q in sl])
    return dict(lo_mm=[round(float(v), 1) for v in lo + a * vox], hi_mm=[round(float(v), 1) for v in lo + b * vox])


res = dict(voxel_mm=vox, grid=list(shape), parity_errors=meta['odd_columns'], components=int(n),
           seeds={k: ('outside' if v == outside else 'solid' if v == 0 else 'line' if v == (inside_labels[0] if inside_labels else -1) else 'label %d' % v)
                  for k, v in seeds.items()})
res['seed_in_solid'] = [k for k, v in seeds.items() if v == 0]
res['blocked'] = len(inside_labels) > 1
res['leak'] = any(v == outside for v in seeds.values())
line = inside_labels[0] if inside_labels else None
if line is not None and line != outside:
    res['line_air_l'] = round(float(sizes[line]) * vox ** 3 / 1e6, 2)
pockets = []
for L in range(1, n + 1):
    if L in (outside,) or L in inside_labels:
        continue
    b = box(L)
    pockets.append(dict(voxels=int(sizes[L]), cm3=round(float(sizes[L]) * vox ** 3 / 1000.0, 2), **b))
pockets.sort(key=lambda d: -d['voxels'])
res['sealed_pockets'] = pockets
if res['leak']:
    # where: close holes up to ~6 mm in a copy of the solid, then the voxels the closing filled that belong to the
    # leaking component and lie inside the closed hull are the openings
    closed = ndimage.binary_closing(solid, structure=ndimage.generate_binary_structure(3, 1), iterations=3)
    lab2, _ = ndimage.label(~closed)
    hull = lab2 != lab2[0, 0, 0]
    holes = closed & ~solid & hull & (lab == outside)
    hl, nh = ndimage.label(holes)
    found = []
    for L in range(1, nh + 1):
        idx = np.argwhere(hl == L)
        if len(idx) < 3:
            continue
        found.append(dict(voxels=int(len(idx)), centre_mm=[round(float(v), 1) for v in lo + (idx.mean(0) + 0.5) * vox],
                          lo_mm=[round(float(v), 1) for v in lo + idx.min(0) * vox], hi_mm=[round(float(v), 1) for v in lo + (idx.max(0) + 1) * vox]))
    found.sort(key=lambda d: -d['voxels'])
    res['leak_openings'] = found[:30]
json.dump(res, open(os.path.join(D, 'flood.json'), 'w'), indent=1)
print('FLOOD', json.dumps({k: v for k, v in res.items() if k != 'sealed_pockets'})[:1500])
print('FLOOD pockets', len(pockets), json.dumps(pockets[:8]))
