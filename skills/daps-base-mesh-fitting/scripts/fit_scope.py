"""Fail-closed fit scope for an existing Blender mesh and its independent copy.

The caller supplies artist-checked vertex IDs. This module only measures and
guards edits; it does not create a head, body, socket, or artistic geometry.
"""
import hashlib
import argparse
import json
import math
from pathlib import Path

SCHEMA = 'daps.fit-scope.1'
TASK_TARGETS = {'base-identity': 'head', 'base-stature': 'body'}
FIT_ENTRIES = {'base-identity': 'fit_identity_blender.place',
               'base-stature': 'fit_stature_blender.place_body',
               'base-fit': 'fit_blender.py build / fit_verify.verify'}
TOLERANCE_MM = .01


class UniqueTargetAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, '_fit_target_seen', False):
            parser.error('--fit-target may be supplied only once')
        namespace._fit_target_seen = True
        setattr(namespace, self.dest, values)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def require_target(task, fit_target):
    need(task in (*TASK_TARGETS, 'base-fit'), 'unknown fit task')
    need(type(fit_target) is str and fit_target in ('head', 'body'),
         'explicit single fit_target=head|body required')
    need(task not in TASK_TARGETS or TASK_TARGETS[task] == fit_target,
         task + ' requires fit_target=' + TASK_TARGETS.get(task, fit_target))
    return fit_target


def file_hash(path):
    with Path(path).open('rb') as f:
        if hasattr(hashlib, 'file_digest'):
            return hashlib.file_digest(f, 'sha256').hexdigest()
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
        return h.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False, separators=(',', ':')).encode('utf8')).hexdigest()


def assess_vertices(before, after, protected, tolerance_mm=TOLERANCE_MM):
    """Compare Blender evaluated coordinates in metres, including expression samples."""
    import numpy as np
    a, b = np.asarray(before, float), np.asarray(after, float)
    ids = np.asarray(protected)
    need(a.ndim == 2 and a.shape == b.shape and a.shape[1] == 3 and len(a) > 0
         and np.isfinite(a).all() and np.isfinite(b).all(), 'evaluated mesh changed topology or is nonfinite')
    need(ids.ndim == 1 and ids.dtype.kind in 'iu' and len(ids) > 0 and
         ids.min() >= 0 and ids.max() < len(a), 'invalid protected vertex IDs')
    delta = np.linalg.norm((b-a)*1000., axis=1)
    locked = float(delta[ids].max())
    moved = int((delta > tolerance_mm).sum())
    need(locked <= tolerance_mm, 'protected neck or boundary ring moved')
    return {'locked_mm': locked, 'moved_vertices': moved,
            'peak_mm': float(delta.max()), 'sampled_vertices': len(a)}


def assess_features(before, after, edges, triangles, regions):
    """Allow facial redesign while rejecting local collapse, extreme stretch and flips."""
    import numpy as np
    a, b = np.asarray(before, float), np.asarray(after, float)
    edges, triangles = np.asarray(edges, int), np.asarray(triangles, int)
    need(edges.ndim == triangles.ndim == 2 and edges.shape[1] == 2 and
         triangles.shape[1] == 3 and len(edges) and len(triangles),
         'face topology missing for feature checks')
    result = {}
    for name in ('eyes', 'mouth', 'jaw'):
        ids = np.asarray(regions[name], int)
        selected_edges = edges[np.isin(edges, ids).any(axis=1)]
        selected_triangles = triangles[np.isin(triangles, ids).any(axis=1)]
        need(len(selected_edges) >= 2 and len(selected_triangles) >= 1,
             'insufficient ' + name + ' topology')
        i, j = selected_edges.T
        initial = np.linalg.norm(a[i]-a[j], axis=1)
        changed = np.linalg.norm(b[i]-b[j], axis=1)
        valid = initial > 1.e-8
        need(valid.any() and (changed[valid] > 1.e-8).all(), name + ' edge collapsed')
        ratios = changed[valid]/initial[valid]
        t = selected_triangles
        na = np.cross(a[t[:, 1]]-a[t[:, 0]], a[t[:, 2]]-a[t[:, 0]])
        nb = np.cross(b[t[:, 1]]-b[t[:, 0]], b[t[:, 2]]-b[t[:, 0]])
        la, lb = np.linalg.norm(na, axis=1), np.linalg.norm(nb, axis=1)
        usable = la > 1.e-12
        need(usable.any() and (lb[usable] > 1.e-12).all(), name + ' face collapsed')
        normal_cos = (na[usable]*nb[usable]).sum(axis=1)/(la[usable]*lb[usable])
        area_ratios = lb[usable]/la[usable]
        # Relative to each feature's own original geometry, not a face-wide
        # displacement cap: landmarks remain free to move for identity fitting.
        need(ratios.min() >= .25 and ratios.max() <= 4. and
             area_ratios.min() >= .1 and area_ratios.max() <= 10. and
             normal_cos.min() > 0., name + ' locally stretched, folded or inverted')
        result[name] = {'edges': int(valid.sum()), 'triangles': int(usable.sum()),
                        'edge_ratio_min': float(ratios.min()),
                        'edge_ratio_max': float(ratios.max()),
                        'area_ratio_min': float(area_ratios.min()),
                        'area_ratio_max': float(area_ratios.max()),
                        'normal_cos_min': float(normal_cos.min())}
    return result


def _array(items, prop='co', width=3, dtype='f'):
    import numpy as np
    out = np.empty((len(items), width), dtype=dtype)
    items.foreach_get(prop, out.ravel())
    return out.tolist()


def _animation(block):
    data = getattr(block, 'animation_data', None)
    if not data:
        return None
    action = data.action
    curves = []
    if action and hasattr(action, 'fcurves'):
        curves = [(f.data_path, f.array_index,
                   [(tuple(k.co), k.interpolation) for k in f.keyframe_points])
                  for f in action.fcurves]
    return {'action': action.name if action else None, 'curves': curves,
            'drivers': [(x.data_path, x.array_index, x.driver.expression if x.driver.type == 'SCRIPTED' else x.driver.type)
                        for x in data.drivers]}


def _mesh_data(obj):
    mesh = obj.data
    keys = mesh.shape_keys
    return {'vertices': _array(mesh.vertices),
            'edges': _array(mesh.edges, 'vertices', 2, 'i'),
            'faces': [tuple(p.vertices) for p in mesh.polygons],
            'uv': [(layer.name, _array(layer.data, 'uv', 2)) for layer in mesh.uv_layers],
            'materials': [m.name if m else None for m in mesh.materials],
            'groups': [(g.name, g.lock_weight) for g in obj.vertex_groups],
            'weights': [[(g.group, round(g.weight, 9)) for g in v.groups] for v in mesh.vertices],
            'keys': [(k.name, _array(k.data), k.relative_key.name if k.relative_key else None,
                      float(k.value), bool(k.mute), k.vertex_group)
                     for k in keys.key_blocks] if keys else [],
            'keys_animation': _animation(keys), 'mesh_animation': _animation(mesh)}


def _modifiers(obj):
    return [(m.name, m.type, getattr(getattr(m, 'object', None), 'name', None),
             getattr(m, 'vertex_group', None), getattr(m, 'strength', None),
             m.show_viewport, m.show_render,
             getattr(m, 'use_deform_preserve_volume', None),
             getattr(m, 'use_vertex_groups', None),
             getattr(m, 'invert_vertex_group', None)) for m in obj.modifiers]


def _object_state(obj):
    import bpy
    state = {'name': obj.name, 'type': obj.type,
             'data': obj.data.name if obj.data else None,
             'matrix': [[float(v) for v in row] for row in obj.matrix_world],
             'parent': obj.parent.name if obj.parent else None,
             'modifiers': _modifiers(obj), 'animation': _animation(obj)}
    if obj.type == 'MESH':
        state['mesh'] = digest(_mesh_data(obj))
        if any(obj.name in scene.objects for scene in bpy.data.scenes):
            import numpy as np
            state['evaluated'] = digest(np.asarray(_evaluated(obj), dtype='<f4').tolist())
        if hasattr(obj.data, 'color_attributes'):
            from fit_appearance import fingerprint
            state['appearance'] = fingerprint(obj)
        else:
            state['appearance'] = digest([(s.material.name if s.material else None,
                                           tuple(s.material.diffuse_color) if s.material else None)
                                          for s in obj.material_slots])
    elif obj.type == 'LATTICE':
        state['lattice'] = (obj.data.points_u, obj.data.points_v, obj.data.points_w,
                            obj.data.interpolation_type_u, obj.data.interpolation_type_v,
                            obj.data.interpolation_type_w,
                            _array(obj.data.points, 'co_deform'))
    elif obj.type == 'ARMATURE':
        state['bones'] = [(b.name, b.parent.name if b.parent else None,
                           tuple(b.head_local), tuple(b.tail_local),
                           tuple(tuple(row) for row in b.matrix_local))
                          for b in obj.data.bones]
        state['pose'] = [(b.name, tuple(tuple(row) for row in b.matrix_basis),
                          [(c.name, c.type, getattr(getattr(c, 'target', None), 'name', None))
                           for c in b.constraints]) for b in obj.pose.bones]
    return state


def _evaluated(obj):
    import bpy
    import numpy as np
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        points = np.empty((len(mesh.vertices), 3), dtype=np.float64)
        mesh.vertices.foreach_get('co', points.ravel())
        return points
    finally:
        evaluated.to_mesh_clear()


def _samples(obj):
    """Read neutral and each native relative key, restoring all key values."""
    keys = obj.data.shape_keys.key_blocks if obj.data.shape_keys else []
    saved = [k.value for k in keys]
    try:
        for k in keys:
            k.value = 0.
        rows = {'neutral': _evaluated(obj)}
        for k in keys:
            if k == obj.data.shape_keys.reference_key:
                continue
            k.value = 1.
            rows[k.name] = _evaluated(obj)
            k.value = 0.
        return rows
    finally:
        for k, value in zip(keys, saved):
            k.value = value
        if keys:
            import bpy
            bpy.context.view_layer.update()


def _protected_ids(target, names, regions):
    import numpy as np
    required = {'neck'} if target == 'body' else {'neck', 'eyes', 'mouth', 'jaw'}
    need(isinstance(regions, dict) and set(regions) == required,
         'explicit ' + ', '.join(sorted(required)) + ' vertex regions required')
    result = {}
    for name, ids in regions.items():
        arr = np.asarray(ids)
        need(arr.ndim == 1 and arr.dtype.kind in 'iu' and len(arr) > 0 and
             arr.min() >= 0 and arr.max() < names, 'invalid ' + name + ' region')
        result[name] = sorted(set(map(int, arr)))
    return result


def _expanded(mesh, regions):
    """Lock the named vertices and their first edge ring to guard the boundary."""
    ids = set(regions['neck'])
    seed = ids.copy()
    for edge in mesh.edges:
        a, b = edge.vertices
        if a in seed or b in seed:
            ids.update((int(a), int(b)))
    return sorted(ids)


def capture_blender(task, fit_target, active_object, protected_object, protected_vertices, source):
    import bpy
    require_target(task, fit_target)
    need(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
         'scope capture requires background Blender with autoexec disabled')
    source = Path(source).resolve(strict=True)
    need(source.suffix.lower() == '.blend' and source.is_file(), 'independent source .blend required')
    need(active_object.type == 'MESH' and active_object.name in bpy.data.objects,
         'active fit object must be an existing mesh')
    need(protected_object is None or (protected_object.type == 'MESH' and
         protected_object.name in bpy.data.objects and protected_object != active_object),
         'welded or ambiguous head/body scope')
    need(protected_object is None or protected_object.data != active_object.data,
         'head and body share one mesh datablock')
    need(protected_object is not None or
         len([o for o in bpy.data.objects if o.type == 'MESH']) == 1,
         'cannot claim absent counterpart while other meshes are loaded')
    if bpy.data.filepath:
        need(Path(bpy.data.filepath).resolve() != source, 'open a separate candidate, never fit the source')
    regions = _protected_ids(fit_target, len(active_object.data.vertices), protected_vertices)
    lock = _expanded(active_object.data, regions)
    bpy.context.view_layer.update()
    scene = {o.name: _object_state(o) for o in bpy.data.objects}
    return {'schema': SCHEMA, 'task': task, 'fit_target': fit_target,
            'source_sha256': file_hash(source), 'source_path': str(source),
            'active_object': active_object.name,
            'protected_object': protected_object.name if protected_object else None,
            'protected_presence': 'present' if protected_object else 'absent',
            'regions': regions, 'lock_ids': lock,
            'before': scene, 'active_mesh': _mesh_data(active_object),
            'before_samples': _samples(active_object)}


def finish_blender(before, allowed_new_objects=(), operation=None, allowed_mask=None):
    import bpy
    need(before.get('schema') == SCHEMA, 'missing fit scope capture')
    active = bpy.data.objects.get(before['active_object'])
    need(active and active.type == 'MESH', 'active fit object disappeared')
    bpy.context.view_layer.update()
    after = {o.name: _object_state(o) for o in bpy.data.objects}
    old_names, new_names = set(before['before']), set(after)
    allowed = set(allowed_new_objects)
    need(new_names-old_names == allowed and old_names <= new_names,
         'fit changed unrelated object set')
    for name in allowed:
        obj = bpy.data.objects[name]
        need(obj.type == 'LATTICE' and any(m.type == 'LATTICE' and m.object == obj for m in active.modifiers),
             'new object is not the active fit lattice')
    for name in old_names-{active.name}:
        need(after[name] == before['before'][name], 'fit changed protected scene object: ' + name)
    prior, current = before['before'][active.name], after[active.name]
    need({k: v for k, v in prior.items() if k not in ('modifiers','evaluated','mesh')} ==
         {k: v for k, v in current.items() if k not in ('modifiers','evaluated','mesh')},
         'fit baked or changed active mesh, shape keys, binding or transform')
    old_mesh, new_mesh = before['active_mesh'], _mesh_data(active)
    need({k:v for k,v in old_mesh.items() if k not in ('groups','weights')} ==
         {k:v for k,v in new_mesh.items() if k not in ('groups','weights')},
         'fit changed basis, topology, UV, material or shape keys')
    if allowed_mask:
        need(len(new_mesh['groups']) == len(old_mesh['groups'])+1 and
             new_mesh['groups'][:-1] == old_mesh['groups'] and
             new_mesh['groups'][-1][0] == allowed_mask and
             all(row[:len(original)] == original for row, original in
                 zip(new_mesh['weights'], old_mesh['weights'])),
             'fit changed original groups or weights')
        mask_index = len(old_mesh['groups'])
        lock = set(before['lock_ids'])
        for i, row in enumerate(new_mesh['weights']):
            added = [v for v in row if v[0] == mask_index]
            need((not added if i in lock else added == [(mask_index, 1.0)]),
                 'fit mask did not lock the neck ring')
    else:
        need(new_mesh == old_mesh, 'fit changed active mesh data')
    need(all(m in current['modifiers'] for m in prior['modifiers']) and
         len(current['modifiers']) == len(prior['modifiers'])+len(allowed),
         'fit removed or changed an existing modifier')
    samples = _samples(active)
    need(samples.keys() == before['before_samples'].keys(), 'expression sample set changed')
    mesh = active.data
    mesh.calc_loop_triangles()
    edges = [tuple(e.vertices) for e in mesh.edges]
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    metrics = {}
    for name, points in samples.items():
        row = assess_vertices(before['before_samples'][name], points, before['lock_ids'])
        if before['fit_target'] == 'head':
            row['features'] = assess_features(before['before_samples'][name], points,
                                              edges, triangles, before['regions'])
        metrics[name] = row
    need(metrics['neutral']['moved_vertices'] > 0, 'fit did not move the selected part')
    need(file_hash(before['source_path']) == before['source_sha256'], 'source changed during fit')
    operation = operation or {}
    need(type(operation) is dict and type(operation.get('entrypoint')) is str and
         operation['entrypoint'] and type(operation.get('tool_version')) is str and
         operation['tool_version'], 'record the actual fit entrypoint and tool version')
    return {'schema': SCHEMA, 'task': before['task'], 'fit_target': before['fit_target'],
            'source_sha256': before['source_sha256'], 'active_object': active.name,
            'protected_object': before['protected_object'],
            'protected_presence': before['protected_presence'], 'regions': before['regions'],
            'before': {k: digest(v) for k, v in before['before'].items()},
            'after': {k: digest(v) for k, v in after.items()}, 'metrics': metrics,
            'operation': {'entrypoint': operation['entrypoint'],
                          'tool_version': operation['tool_version'],
                          'blender_version': bpy.app.version_string,
                          'background': bpy.app.background},
            'status': 'needs_visual_review', 'signoff': None}


def reopen_blender(scope, source, candidate):
    """Run in a fresh background Blender process after opening the saved candidate."""
    import bpy
    source, candidate = Path(source).resolve(strict=True), Path(candidate).resolve(strict=True)
    need(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute and
         bpy.data.filepath and Path(bpy.data.filepath).resolve() == candidate and
         source != candidate, 'open the independent candidate in a fresh safe Blender process')
    need(scope['source_sha256'] == file_hash(source), 'original source changed')
    reopened = {o.name: digest(_object_state(o)) for o in bpy.data.objects}
    need(reopened == scope['after'], 'reopened candidate differs from fit scope')
    result = dict(scope, candidate_sha256=file_hash(candidate), reopen=reopened)
    validate_receipt(result, source, candidate, scope['fit_target'])
    return result


def body_study_scope(build, source, candidate, neck_ids, checks, variant_names):
    """Seal the legacy no-head body builder using its saved and reopened scene.

    The synthetic measurement head used by older checks is excluded here.
    """
    import bpy
    require_target('base-fit', build.get('fit_target'))
    need(build['fit_target'] == 'body' and bpy.app.background and
         not bpy.context.preferences.filepaths.use_scripts_auto_execute and
         Path(bpy.data.filepath).resolve() == Path(candidate).resolve(strict=True),
         'body study needs an independently reopened candidate')
    names = [str(v) + '.Body' for v in variant_names]
    need(names and len(names) == len(set(names)) and
         {o.name for o in bpy.context.scene.objects if o.type == 'MESH'} == set(names),
         'body study contains a head or an unexpected mesh')
    reopened = {o.name: digest(_object_state(o)) for o in bpy.context.scene.objects}
    need(build.get('after') == reopened and build.get('source_sha256') == file_hash(source),
         'body study save/reopen or source fingerprint differs')
    need(set(checks) == set(variant_names), 'body study measurements differ from saved variants')
    metrics = {}
    for variant in variant_names:
        measured = checks[variant]
        locked = measured['locked_mm']
        need(type(locked) in (float, int) and math.isfinite(locked) and
             0 <= locked <= TOLERANCE_MM, 'body study neck cage moved')
        metrics[variant] = {'locked_mm': float(locked),
                            'sampled_vertices': len(bpy.data.objects[variant+'.Body'].data.vertices)}
    return {'schema': SCHEMA, 'mode': 'body_study', 'task': 'base-fit', 'fit_target': 'body',
            'source_sha256': build['source_sha256'], 'candidate_sha256': file_hash(candidate),
            'active_objects': names, 'active_object': names[0],
            'protected_object': None, 'protected_presence': 'absent',
            'regions': {'neck': list(neck_ids)}, 'before': build['before'],
            'after': build['after'], 'reopen': reopened, 'metrics': metrics,
            'operation': {'entrypoint': FIT_ENTRIES['base-fit'],
                          'tool_version': '0.3.1', 'blender_version': bpy.app.version_string,
                          'background': True},
            'status': 'needs_visual_review', 'signoff': None}


def validate_receipt(scope, source, candidate, expected_target):
    """Offline receipt gate. A reopened Blender check must fill `reopen` separately."""
    need(isinstance(scope, dict) and scope.get('schema') == SCHEMA and
         scope.get('fit_target') == expected_target and
         scope.get('task') in (*TASK_TARGETS, 'base-fit'), 'new fit scope/target required')
    require_target(scope['task'], scope['fit_target'])
    operation = scope.get('operation')
    need(isinstance(operation, dict) and type(operation.get('entrypoint')) is str and
         operation['entrypoint'] and type(operation.get('tool_version')) is str and
         operation['tool_version'] and type(operation.get('blender_version')) is str and
         operation['blender_version'] and operation.get('background') is True,
         'actual Blender fit entrypoint/version not recorded')
    need(operation['entrypoint'] == FIT_ENTRIES[scope['task']],
         'DAPS fitting report does not match the recorded operation')
    need(scope.get('status') == 'needs_visual_review' and scope.get('signoff', 'missing') is None,
         'scope cannot sign its own visual acceptance')
    need(not Path(source).samefile(candidate) and scope.get('source_sha256') == file_hash(source) and
         scope.get('candidate_sha256') == file_hash(candidate), 'fit scope file hash mismatch')
    active, protected = scope.get('active_object'), scope.get('protected_object')
    need(type(active) is str and active and
         (protected is None or type(protected) is str and protected != active),
         'welded or ambiguous fit objects')
    need(scope.get('protected_presence') == ('present' if protected else 'absent'),
         'counterpart presence not measured')
    before, after, reopened = (scope.get(k) for k in ('before', 'after', 'reopen'))
    if scope.get('mode') == 'body_study':
        need(expected_target == 'body' and scope['task'] == 'base-fit' and protected is None and
             isinstance(before, dict) and len(before) == 1 and
             isinstance(after, dict) and reopened == after and
             isinstance(scope.get('active_objects'), list) and
             len(scope['active_objects']) > 0 and
              active == scope['active_objects'][0] and
             len(scope['active_objects']) == len(set(scope['active_objects'])) and
             set(scope['active_objects']) <= set(after) and
             set(scope['active_objects']) == {n for n in after if n.endswith('.Body')} and
             all(isinstance(v, str) and len(v) == 64 for v in (*before.values(), *after.values())) and
             isinstance(scope.get('build_sha256'), str) and len(scope['build_sha256']) == 64,
             'body study source or candidate was not reopened')
        regions = scope.get('regions')
        need(isinstance(regions, dict) and set(regions) == {'neck'} and
             isinstance(regions['neck'], list) and len(regions['neck']) >= 8 and
             all(type(i) is int and i >= 0 for i in regions['neck']),
             'body study neck ring not measured')
        metrics = scope.get('metrics')
        need(isinstance(metrics, dict) and set(metrics) ==
             {n.removesuffix('.Body') for n in scope['active_objects']} and
             all(isinstance(m, dict) and type(m.get('sampled_vertices')) is int and
                 m['sampled_vertices'] > 0 and type(m.get('locked_mm')) in (float, int) and
                 math.isfinite(m['locked_mm']) and 0 <= m['locked_mm'] <= TOLERANCE_MM
                 for m in metrics.values()), 'body study neck verification missing')
        return expected_target
    need(scope['task'] in TASK_TARGETS and 'mode' not in scope and
         all(isinstance(v, dict) for v in (before, after, reopened)) and
         reopened == after and active in before and active in after and
         set(before) <= set(after) and before[active] != after[active] and
         (protected is None or protected in before and before[protected] == after[protected]) and
         all(type(v) is str and len(v) == 64 for d in (before, after) for v in d.values()),
         'missing independent reopened fingerprints')
    need(all(before[k] == after[k] for k in before if k != active),
         'other scene object changed')
    required = {'neck'} if expected_target == 'body' else {'neck', 'eyes', 'mouth', 'jaw'}
    regions = scope.get('regions')
    need(isinstance(regions, dict) and set(regions) == required and
         all(isinstance(v, list) and v and all(type(i) is int and i >= 0 for i in v) for v in regions.values()),
         'missing protected vertex regions')
    metrics = scope.get('metrics')
    need(isinstance(metrics, dict) and isinstance(metrics.get('neutral'), dict) and
         all(isinstance(m, dict) and type(m.get('moved_vertices')) is int and
             type(m.get('sampled_vertices')) is int and m['sampled_vertices'] > 0 and
             0 <= m['moved_vertices'] <= m['sampled_vertices'] and
             all(max(ids) < m['sampled_vertices'] for ids in regions.values()) and
             type(m.get('locked_mm')) in (float, int) and math.isfinite(m['locked_mm']) and
             0 <= m['locked_mm'] <= TOLERANCE_MM for m in metrics.values())
         and metrics['neutral']['moved_vertices'] > 0,
         'protected vertices were not measured or moved')
    if expected_target == 'head':
        need(all(isinstance(m.get('features'), dict) and
                 set(m['features']) == {'eyes', 'mouth', 'jaw'} and
                 all(type(v.get('edges')) is int and v['edges'] >= 2 and
                     type(v.get('triangles')) is int and v['triangles'] >= 1 and
                     all(type(v.get(k)) in (int, float) and math.isfinite(v[k]) for k in
                         ('edge_ratio_min','edge_ratio_max','area_ratio_min','area_ratio_max','normal_cos_min')) and
                     .25 <= v['edge_ratio_min'] <= v['edge_ratio_max'] <= 4. and
                     .1 <= v['area_ratio_min'] <= v['area_ratio_max'] <= 10. and v['normal_cos_min'] > 0.
                     for v in m['features'].values()) for m in metrics.values()),
             'eye, mouth or jaw geometry check missing')
    return expected_target
