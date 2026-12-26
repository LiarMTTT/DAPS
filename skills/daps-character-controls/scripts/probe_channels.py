"""Measure named control channels in a disposable Blender background process.

Only JSON data is accepted. No expressions, path resolution, handlers, keys or saves.
All inputs use the original channels on this frame as their starting point.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector


def options():
    flags, args = sys.argv[:sys.argv.index('--')], sys.argv[sys.argv.index('--') + 1:]
    if (not bpy.app.background or not bpy.data.filepath or
            not {'--factory-startup', '--disable-autoexec', '--offline-mode'} <= set(flags)
            or bpy.context.preferences.filepaths.use_scripts_auto_execute
            or getattr(bpy.app, 'online_access', False)):
        raise SystemExit('Load one file in a factory, offline, background process, autoexec off')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--spec', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--include-hidden', action='store_true',
                    help='Allow explicitly named hidden inputs for diagnosis only')
    a = ap.parse_args(args)
    if a.out.suffix.lower() != '.json' or a.out.exists() or not a.out.parent.is_dir():
        ap.error('Use a new JSON path inside an existing report directory')
    if a.spec.suffix.lower() != '.json' or not a.spec.is_file():
        ap.error('Supply a JSON spec')
    return a


def fields(row, required, optional=()):
    if not isinstance(row, dict) or set(row) - set(required) - set(optional) or set(required) - set(row):
        raise ValueError(f'Expected {required}, optional {optional}: {row}')
    for field in ('object', 'rig', 'bone', 'key', 'owner', 'id', 'name'):
        if field in row and (not isinstance(row[field], str) or not row[field].strip()):
            raise ValueError('Supply a non-empty name for ' + field)


def series(seq):
    if not isinstance(seq, list) or not seq:
        raise ValueError('Expected a non-empty list')
    return seq


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate field: {key}')
        result[key] = value
    return result


def object_in_layer(name, armature=False):
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Use a named object')
    obj = bpy.context.view_layer.objects[name]
    if armature and (obj.type != 'ARMATURE' or obj.data.pose_position != 'POSE'):
        raise ValueError(f'Expected a pose armature: {name}')
    return obj


def exposed(obj, bone):
    p = obj.pose.bones[bone.name]
    return (obj.visible_get() and not obj.hide_select and obj in bpy.context.selectable_objects and
            not getattr(p, 'hide', bone.hide) and not bone.hide_select and
            (not bone.collections or any(c.is_visible_effectively for c in bone.collections)))


def parameter(obj, name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError('Use a named owner')
    if name == '@data' and sum(o.data == obj.data for o in bpy.data.objects if o.type == 'ARMATURE') != 1:
        raise ValueError('Refusing shared armature data. Use object or bone properties instead.')
    return {'@object': obj, '@data': obj.data}.get(name) if name in ('@object', '@data') else obj.pose.bones[name]


def prop_step(obj, row, include_hidden=False):
    fields(row, ('owner', 'key', 'value'))
    owner = parameter(obj, row['owner'])
    if not include_hidden:
        if obj not in bpy.context.selectable_objects or (
                row['owner'] not in ('@data', '@object') and not exposed(obj, owner.bone)):
            raise ValueError('Hidden or not selectable: ' + row['owner'])
    key, val = row['key'], row['value']
    old = owner[key]
    if type(old) not in (bool, int, float) or type(val) not in (bool, int, float):
        raise ValueError(f'Expected numeric custom property {key}')
    info = owner.id_properties_ui(key).as_dict()
    if (not math.isfinite(val) or type(old)(val) != val or
            not info.get('min', -math.inf) <= val <= info.get('max', math.inf)):
        raise ValueError(f'Check type/range of {key}')
    return owner, key, old, type(old)(val)


def bone_step(obj, row, include_hidden):
    fields(row, ('bone', 'channel', 'axis', 'value'))
    p = obj.pose.bones[row['bone']]
    op, val, ax = row['channel'], row['value'], row['axis']
    if op not in ('location_add', 'rotation_deg', 'scale_set') or ax not in ('X', 'Y', 'Z'):
        raise ValueError(f'Invalid channel or axis: {row}')
    if type(val) not in (int, float) or not math.isfinite(val):
        raise ValueError(f'Invalid number: {row}')
    i = 'XYZ'.index(ax)
    if not include_hidden and not exposed(obj, p.bone):
        raise ValueError(f'Hidden or not selectable: {p.name}')
    if op == 'location_add':
        if p.lock_location[i] or p.bone.use_connect:
            raise ValueError(f'Location locked or connected: {p.name}')
        attr = 'location'
    elif op == 'scale_set':
        if p.lock_scale[i] or val <= 0:
            raise ValueError(f'Scale locked or nonpositive: {p.name}')
        attr = 'scale'
    else:
        if p.lock_rotation[i] or p.rotation_mode == 'AXIS_ANGLE' or abs(val) >= 180:
            raise ValueError(f'Check rotation locks, mode and angle: {p.name}')
        if p.rotation_mode == 'QUATERNION':
            if any(p.lock_rotation) or (p.lock_rotations_4d and p.lock_rotation_w):
                raise ValueError(f'Quaternion component locked: {p.name}')
            attr = 'rotation_quaternion'
        else:
            attr = 'rotation_euler'
    old = getattr(p, attr).copy()
    new = old.copy()
    if attr == 'rotation_quaternion':
        axis = Vector(tuple(int(j == i) for j in range(3)))
        new = old @ Quaternion(axis, math.radians(val))
    elif attr == 'rotation_euler':
        new[i] += math.radians(val)
    elif attr == 'scale':
        new[i] = val
    else:
        new[i] += val
    return p, attr, old, new


def read_channel(obj, owner_name, key, prop):
    # Read local channels as stored. The world response can change even when
    # a driver has replaced the requested local input (or vice versa).
    if prop:
        if owner_name == '@object':
            return [obj[key]]
        if owner_name == '@data':
            return [obj.data[key]]
        return [obj.pose.bones[owner_name][key]]
    return list(getattr(obj.pose.bones[owner_name], key))


def read_pair(obj, graph, token):
    return {'stored': read_channel(obj, *token),
            'evaluated': read_channel(obj.evaluated_get(graph), *token)}


def read_step(obj, step):
    if 'bone' in step:
        p, key, _, _ = bone_step(obj, step, True)
        return p.name, key, False
    fields(step, ('owner', 'key', 'value'))
    return step['owner'], step['key'], True


def capture(obj, desc, graph):
    live = obj.evaluated_get(graph)
    if 'key' in desc:
        keys = obj.data.shape_keys
        return float(keys.evaluated_get(graph).key_blocks[desc['key']].value)
    if 'bone' not in desc:
        return live.matrix_world.copy(), []
    bone = live.pose.bones[desc['bone']]
    mat = live.matrix_world @ bone.matrix
    points = [live.matrix_world @ bone.tail]
    count = bone.bone.bbone_segments
    if count > 1:
        points.extend(mat @ bone.bbone_segment_matrix(i, rest=False)
                      for i in range(count + 1))
    return mat, points


def angle(a, b):
    q = a.to_quaternion().rotation_difference(b.to_quaternion())
    return math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))


def difference(before, after, unit):
    if isinstance(before, float):
        return dict(start=before, end=after, delta=after-before)
    (a, u), (b, v) = before, after
    diff = b.translation-a.translation
    row = dict(mm=unit*diff.length, delta_mm=[x*unit for x in diff], degrees=angle(a, b),
               matrix_max=max(abs(x-y) for r, s in zip(a, b) for x, y in zip(r, s)))
    if u:
        row.update(tail_mm=(v[0]-u[0]).length*unit,
                   length_delta_mm=((v[0]-b.translation).length-(u[0]-a.translation).length)*unit)
    if len(u) > 1:
        if len(u) != len(v):
            raise ValueError('Segment count changed')
        segs = list(zip(u[1:], v[1:]))
        row.update(segments=len(segs)-1,
                   inner_mm=max((x.translation-y.translation).length*unit for x, y in segs[1:-1]),
                   inner_deg=max(angle(x, y) for x, y in segs[1:-1]))
    return row


def main():
    a = options()
    spec = json.loads(a.spec.read_text('utf-8-sig'), object_pairs_hook=unique_pairs)
    fields(spec, ('rig', 'watch', 'trials'))
    obj = object_in_layer(spec['rig'], True)
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    targets = {}
    for t in series(spec['watch']):
        fields(t, ('id',), ('object', 'bone', 'key'))
        ident = t['id']
        if not isinstance(ident, str) or not ident or ident in targets or ('bone' in t and 'key' in t):
            raise ValueError(f'Check output ID/type: {ident}')
        target = object_in_layer(t.get('object', obj.name), 'bone' in t)
        targets[ident] = (target, t)
    for trial in series(spec['trials']):
        fields(trial, ('name', 'move'), ('setup',))
        for step in series(trial['move']):
            if 'bone' in step:
                fields(step, ('bone', 'channel', 'axis', 'value'))
                p = obj.pose.bones[step['bone']]
                handle = '@input/' + p.name
                if handle in targets and targets[handle][1].get('id'):
                    raise ValueError('Output ID @input/ is reserved')
                targets[handle] = (obj, dict(bone=p.name))

    touch_data = any(step.get('owner') == '@data' for trial in spec['trials']
                     for step in trial.get('setup', []) + trial['move'])

    def update():
        for _ in range(3):
            if touch_data:
                obj.data.update_tag()
            obj.update_tag()
            bpy.context.view_layer.update()

    def snapshot():
        return {i: capture(o, t, graph) for i, (o, t) in targets.items()}

    def compare(start, end):
        return {i: difference(data, end[i], scene.unit_settings.scale_length*1000)
                for i, data in start.items()}

    def peak(start, end):
        rows = list(compare(start, end).values())
        return dict(distance_mm=max(max(r.get(k, 0.) for k in ('mm', 'tail_mm', 'inner_mm')) for r in rows),
                    rotation_deg=max(max(r.get('degrees', 0.), r.get('inner_deg', 0.)) for r in rows),
                    matrix_max=max(r.get('matrix_max', 0.) for r in rows),
                    key_max=max(abs(r.get('delta', 0.)) for r in rows))

    update()
    original = snapshot()
    results = {}
    for trial in spec['trials']:
        name = trial['name']
        if not isinstance(name, str) or not name or name in results:
            raise ValueError(f'Expected distinct trial names: {name}')
        props, channels, applied = [], [], {}
        setup = trial.get('setup', [])
        if not isinstance(setup, list):
            raise ValueError('Expected a list of setup properties')
        tracked = dict.fromkeys(read_step(obj, step) for step in setup + trial['move'])
        before = {key: read_pair(obj, graph, key) for key in tracked}
        reads = []
        seen = set()
        try:
            for stage, steps in (('setup', setup), ('move', trial['move'])):
                requested = {}
                for step in steps:
                    if 'bone' in step:
                        if stage == 'setup':
                            raise ValueError('Use custom properties for setup')
                        p, key, old, new = bone_step(obj, step, a.include_hidden)
                        token = ('bone', p.name, key, step['axis'] if key != 'rotation_quaternion' else '')
                        if token in seen:
                            raise ValueError(f'Repeated transform: {token}')
                        seen.add(token)
                        channels.append((p, key, old))
                        requested[p.name, key, False] = list(new)
                        setattr(p, key, new)
                    else:
                        owner, key, old, new = prop_step(obj, step, a.include_hidden)
                        token = ('property', stage, step['owner'], key)
                        if token in seen:
                            raise ValueError(f'Repeated setting: {token}')
                        seen.add(token)
                        props.append((owner, key, old))
                        requested[step['owner'], key, True] = [new]
                        owner[key] = new
                update()
                for channel_id, value in requested.items():
                    owner_name, channel, prop = channel_id
                    reads.append(dict(stage=stage, owner=owner_name, channel=channel,
                                      property=prop, requested=value,
                                      **read_pair(obj, graph, channel_id)))
                applied[stage] = [{'owner': step['owner'], 'key': step['key'],
                                   'value': parameter(obj, step['owner'])[step['key']]}
                                  for step in steps if 'owner' in step]
                if stage == 'setup':
                    baseline = snapshot()
            moved = snapshot()
            update()
            repeated = snapshot()
            inputs = {p.name: dict(exposed=bool(exposed(obj, p.bone)), deform=p.bone.use_deform,
                                   rotation_mode=p.rotation_mode) for p, _, _ in channels}
            row = dict(inputs=inputs, settings=applied, setup_change=peak(original, baseline),
                       response=compare(baseline, moved), repeated=peak(moved, repeated))
        finally:
            for p, key, old in reversed(channels):
                setattr(p, key, old)
            for owner, key, old in reversed(props):
                owner[key] = old
            update()
        row['readback'] = reads
        row['reset_channels'] = [dict(owner=k[0], channel=k[1], property=k[2],
                                      before=base, after=read_pair(obj, graph, k))
                                 for k, base in before.items()]
        row['restored'] = peak(original, snapshot())
        results[name] = row
    report = dict(blender=bpy.app.version_string, frame=scene.frame_current,
                  units=scene.unit_settings.system, scale_length=scene.unit_settings.scale_length,
                  autoexec_fail=bpy.app.autoexec_fail, spec=spec, trials=results)
    data = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    with a.out.open('x', encoding='utf-8') as f:
        f.write(data + '\n')
    print('DAPS: measured', len(results), 'trials and', len(targets), 'targets')


if __name__ == '__main__':
    main()
