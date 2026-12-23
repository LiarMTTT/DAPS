"""Run only via Blender --background --factory-startup --disable-autoexec."""
from pathlib import Path
import sys
import json
import bpy

if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('requires a clean, unsaved background process')
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_console import inspect, trial, comparison_svg
from xml.etree import ElementTree

outer = [(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)]
rim = [(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]
rows = [[(x,y,z) for x,y,_ in rim] for z in (-.25,-.5)]
mesh = bpy.data.meshes.new('synthetic-opening')
mesh.from_pydata(outer + rim, [], [(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)])
mesh.update()
obj = bpy.data.objects.new('local-trial',mesh)
for v in mesh.vertices:
    v.select = v.index >= 4
token = inspect(obj)['token']
params = dict(token=token, indices=[4,5,6,7], bounds=((-1,1),(-1,1),(-.6,.1)))
pairs = list(zip(rim,rows[0])) + list(zip(rows[0],rows[1]))
failures = []

def reject(target, msg, **args):
    count = len(bpy.data.meshes)
    state = inspect(target)
    try:
        trial(target, **args)
    except ValueError as exc:
        assert msg in str(exc), str(exc)
        failures.append(msg)
    else:
        raise AssertionError('incorrectly accepted '+msg)
    assert count == len(bpy.data.meshes) and inspect(target) == state

wall, result = trial(obj, **params, rows=rows, pairs=pairs)
assert len(wall.polygons)==12 and len(wall.vertices)==16
preview = comparison_svg(obj, wall, result)
assert len(ElementTree.fromstring(preview).findall('.//{*}path')) >= 6
if '--' in sys.argv:
    with Path(sys.argv[sys.argv.index('--')+1]).open('x',encoding='utf-8') as f:
        f.write(preview)
assert all(tuple(wall.vertices[i].co)==p for i,p in enumerate(outer+rim))
assert len(mesh.polygons)==4 and inspect(obj)['token']==token
bad = [row[1:] + row[:1] for row in rows]
reject(obj, 'pair_not_connected', **params, rows=bad, pairs=pairs)
reject(obj, 'outside_allowed_bbox', **dict(params,bounds=((-1,1),(-1,1),(-.3,.1))),
       rows=rows, pairs=pairs)
reject(obj, 'selection mismatch', **dict(params,indices=[4,5,6]), rows=rows, pairs=pairs)
already = bpy.data.objects.new('existing',wall)
for v in wall.vertices:
    v.select = 4 <= v.index < 8
reject(already, 'wall already present', **dict(params,token=inspect(already)['token']),
       rows=rows, pairs=pairs)
deltas = [(0,0,-.1)]*4
fit, fit_result = trial(obj, **params, moves=deltas, max_motion=.2)
assert abs(fit.vertices[5].co.z+.1)<1e-6 and inspect(obj)['token']==token
reject(obj,'motion_limit',**params,moves=deltas,max_motion=.05)
try:
    comparison_svg(obj, fit, result)
except ValueError as exc:
    assert 'revision mismatch' in str(exc)
else:
    raise AssertionError('preview used stale result')
mesh.vertices[0].co.x += .1
reject(obj,'stale revision',**params,moves=deltas,max_motion=.2)
print('DAPS_CONSOLE_RESULT='+json.dumps(dict(wall=result, fit=fit_result,
      rejected=failures, failed_trials_left_no_mesh=True, blender=bpy.app.version_string)))
