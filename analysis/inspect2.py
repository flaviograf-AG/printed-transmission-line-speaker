# READ-ONLY inspection #2. Never saves the .blend.
import bpy, bmesh, json, sys, runpy
from mathutils import Vector
out_path = sys.argv[sys.argv.index('--') + 1]
import importlib.util, os
spec = importlib.util.spec_from_file_location('insp', os.path.join(os.path.dirname(__file__), 'inspect_lib.py'))
insp = importlib.util.module_from_spec(spec); spec.loader.exec_module(insp)
obj = bpy.data.objects['new']
res = {}
res['z657'] = insp.slice_obj(obj, 2, 657.0)
res['z92'] = insp.slice_obj(obj, 2, 92.0)
res['x150'] = insp.slice_obj(obj, 0, 150.0)
res['ring'] = []
y = -190.0
while y <= -60.0:
    res['ring'].append({'pos': y, 'loops': [{k: v for k, v in l.items() if k != 'pts'} for l in insp.slice_obj(obj, 1, y)]})
    y += 2.5
json.dump(res, open(out_path, 'w'))
print('WROTE', out_path)
