"""Small synthetic scope regression; run in a separate background Blender process.

The fixture is a generic curved grid for guard testing, not a character asset.
All files are written only under DAPS_TEST_ROOT, supplied by the caller.
"""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'skills'/'daps-base-mesh-fitting'/'scripts'))
import bpy
import numpy as np
from fit_scope import (capture_blender, finish_blender, file_hash, reopen_blender,
                       require_target, assess_features, UniqueTargetAction)
from fit_identity_blender import place
from fit_stature_blender import place_body


def must_fail(callback):
    try:
        callback()
    except (ValueError, TypeError, SystemExit):
        return
    raise AssertionError('unsafe operation unexpectedly passed')


def must_fail_protected(callback, object_name):
    try:
        callback()
    except ValueError as exc:
        assert 'fit changed protected scene object: '+object_name in str(exc), str(exc)
        return
    raise AssertionError('protected object mutation unexpectedly passed')


def test_pure():
    must_fail(lambda: require_target('base-fit', None))
    must_fail(lambda: require_target('base-identity', 'body'))
    must_fail(lambda: require_target('base-stature', 'head'))
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--fit-target', action=UniqueTargetAction)
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()):
        must_fail(lambda: p.parse_args(['--fit-target','head','--fit-target','body']))
    a = np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[1.,1.,0.]])
    b = a.copy(); b[3,2] = .001
    from fit_scope import assess_vertices
    assert assess_vertices(a,b,[0])['moved_vertices'] == 1
    must_fail(lambda: assess_vertices(a,b,[3]))
    edges = [[0,1],[1,3],[3,2],[2,0],[0,3]]
    tris = [[0,1,3],[0,3,2]]
    regions = {'eyes':[0,1], 'mouth':[1,3], 'jaw':[2,3]}
    assert assess_features(a,b,edges,tris,regions)['eyes']['edges'] >= 2
    flipped = a.copy(); flipped[3] = [0.,0.,0.]
    must_fail(lambda: assess_features(a,flipped,edges,tris,regions))


def fixture(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = 11
    verts = [(x*.06-.3, .02*(1-(x*.06-.3)**2/.09), z*.06)
             for z in range(n) for x in range(n)]
    faces = [(z*n+x,z*n+x+1,(z+1)*n+x+1,(z+1)*n+x)
             for z in range(n-1) for x in range(n-1)]
    mesh = bpy.data.meshes.new('SyntheticHeadGrid')
    mesh.from_pydata(verts, [], faces); mesh.update()
    head = bpy.data.objects.new('Head', mesh)
    bpy.context.scene.collection.objects.link(head)
    head.shape_key_add(name='Basis')
    blink = head.shape_key_add(name='Blink')
    for x in (2,3,4,6,7,8):
        blink.data[7*n+x].co.y += .001
    body_mesh = bpy.data.meshes.new('SyntheticBodyCube')
    body_verts = [(x*.06-.3, .01*(1-(x*.06-.3)**2/.09), z*.06-.6)
                  for z in range(n) for x in range(n)]
    body_mesh.from_pydata(body_verts, [], faces)
    body_mesh.update()
    body = bpy.data.objects.new('Body', body_mesh)
    bpy.context.scene.collection.objects.link(body)
    source = folder/'synthetic-source.blend'
    candidate = folder/'synthetic-candidate.blend'
    assert not source.exists() and not candidate.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(source), check_existing=False)
    source_hash = file_hash(source)
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), check_existing=False)
    regions = {'neck': list(range(n)), 'jaw': [2*n+x for x in (3,4,5,6,7)],
               'mouth': [4*n+x for x in (3,4,5,6,7)],
               'eyes': [7*n+x for x in (2,3,4,6,7,8)]}
    must_fail(lambda: capture_blender('base-identity','body',head,body,regions,source))
    bad = capture_blender('base-identity','head',head,body,regions,source)
    body.location.x = .01
    must_fail_protected(lambda: finish_blender(bad, operation={
        'entrypoint':'synthetic','tool_version':'0.3.1'}), 'Body')
    body.location.x = 0.
    bpy.context.view_layer.update()
    delta = np.zeros((64,3),float)
    delta[:,1] = 5.
    mod, scope = place(head, 'FIT.face.synthetic', (4,4,4), (100.,100.,100.),
                       (0.,0.,300.), delta, fit_target='head', protected_object=body,
                       protected_vertices=regions, source=source)
    assert mod.type == 'LATTICE' and scope['fit_target']=='head'
    assert scope['metrics']['neutral']['features']['mouth']['edges'] > 0
    must_fail(lambda: place(head, 'FIT.zero.synthetic', (4,4,4), (100.,100.,100.),
                            (0.,0.,300.), delta, strength=0., fit_target='head',
                            protected_object=body, protected_vertices=regions, source=source))
    assert 'FIT.zero.synthetic' not in head.modifiers
    assert bpy.data.objects.get('FIT.zero.synthetic') is None
    assert head.vertex_groups.get('FIT.zero.synthetic.mask') is None
    assert file_hash(source) == source_hash
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), check_existing=False)
    (folder/'scope.partial.json').write_text(json.dumps(scope,ensure_ascii=False),encoding='utf8')
    print('synthetic head fit saved',candidate)

    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    body = bpy.data.objects['Body']; head = bpy.data.objects['Head']
    body_candidate = folder/'synthetic-body-candidate.blend'
    assert not body_candidate.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(body_candidate),check_existing=False)
    body_regions = {'neck': list(range(10*n,11*n))}
    before = capture_blender('base-stature','body',body,head,body_regions,source)
    original = head.data.vertices[15].co.copy()
    head.data.vertices[15].co.x += .01
    must_fail_protected(lambda: finish_blender(before, operation={
        'entrypoint':'synthetic-negative','tool_version':'0.3.1'}), 'Head')
    head.data.vertices[15].co = original
    bpy.context.view_layer.update()
    before = capture_blender('base-stature','body',body,head,body_regions,source)
    head.data.shape_keys.key_blocks['Blink'].value = .5
    must_fail_protected(lambda: finish_blender(before, operation={
        'entrypoint':'synthetic-negative','tool_version':'0.3.1'}), 'Head')
    head.data.shape_keys.key_blocks['Blink'].value = 0.
    bpy.context.view_layer.update()
    body_delta = np.zeros((64,3),float); body_delta[:,1] = 5.
    body_mod, body_scope = place_body(body, 'FIT.body.synthetic', (4,4,4),
                                      (100.,100.,100.), (0.,0.,-300.), body_delta,
                                      fit_target='body', protected_object=head,
                                      protected_vertices=body_regions, source=source)
    assert body_mod.type == 'LATTICE' and body_scope['metrics']['neutral']['moved_vertices'] > 0
    assert body_scope['before']['Head'] == body_scope['after']['Head']
    assert file_hash(source) == source_hash
    bpy.ops.wm.save_as_mainfile(filepath=str(body_candidate),check_existing=False)
    (folder/'body.scope.partial.json').write_text(json.dumps(body_scope,ensure_ascii=False),encoding='utf8')
    print('synthetic body fit saved',body_candidate)


def reopen(folder):
    from copy import deepcopy
    from fit_scope import validate_receipt
    source = folder/'synthetic-source.blend'
    candidate = folder/'synthetic-candidate.blend'
    scope = json.loads((folder/'scope.partial.json').read_text('utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False,use_scripts=False)
    sealed = reopen_blender(scope, source, candidate)
    must_fail(lambda: validate_receipt(sealed, source, candidate, 'body'))
    for key, value in (('area_ratio_max', 11.), ('normal_cos_min', -1.)):
        bad = deepcopy(sealed)
        bad['metrics']['neutral']['features']['jaw'][key] = value
        must_fail(lambda: validate_receipt(bad, source, candidate, 'head'))
    (folder/'scope.verified.json').write_text(json.dumps(sealed,ensure_ascii=False),encoding='utf8')
    print('synthetic reopened scope passed',sealed['fit_target'],sealed['metrics']['neutral']['moved_vertices'])
    body_candidate = folder/'synthetic-body-candidate.blend'
    body_scope = json.loads((folder/'body.scope.partial.json').read_text('utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(body_candidate),load_ui=False,use_scripts=False)
    body_sealed = reopen_blender(body_scope,source,body_candidate)
    bad = deepcopy(body_sealed)
    bad['operation']['entrypoint'] = 'self_authored_mesh_generator.py'
    must_fail(lambda: validate_receipt(bad, source, body_candidate, 'body'))
    bad = deepcopy(body_sealed)
    bad['after']['Head'] = bad['reopen']['Head'] = '0' * 64
    must_fail(lambda: validate_receipt(bad, source, body_candidate, 'body'))
    (folder/'body.scope.verified.json').write_text(json.dumps(body_sealed,ensure_ascii=False),encoding='utf8')
    print('synthetic reopened scope passed',body_sealed['fit_target'],
          body_sealed['metrics']['neutral']['moved_vertices'])


if __name__ == '__main__':
    test_pure()
    test_root = Path(os.environ['DAPS_TEST_ROOT']).resolve(strict=True)
    folder = Path(os.environ.get('DAPS_FIT_SCOPE_OUT',test_root/'fit-scope-synthetic')).absolute()
    assert folder == folder.resolve() and folder.is_relative_to(test_root)
    folder.mkdir(exist_ok=True)
    stage = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else None
    if stage == 'build':
        fixture(folder)
    elif stage == 'reopen':
        reopen(folder)
    else:
        raise ValueError('expected -- build or -- reopen')
