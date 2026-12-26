"""Measure one existing limb in a disposable, offline Blender process. No keys or saves."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector


def arguments():
    argv = sys.argv
    flags = argv[1:argv.index('--')] if '--' in argv else []
    if (not bpy.app.background or not bpy.data.filepath
            or '--disable-autoexec' not in flags or '--offline-mode' not in flags
            or bpy.context.preferences.filepaths.use_scripts_auto_execute
            or getattr(bpy.app, 'online_access', False)):
        raise SystemExit('Use a disposable offline background process with auto-execution disabled')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rig', required=True)
    ap.add_argument('--output-rig', help='Defaults to the input armature')
    ap.add_argument('--chain', nargs=3, required=True, metavar=('BASE', 'MIDDLE', 'END'))
    ap.add_argument('--watch', action='append', default=[], help='Extra output bone, repeatable')
    ap.add_argument('--ik', required=True, help='Position control')
    ap.add_argument('--fk', help='Rotation control on the second segment')
    ap.add_argument('--fk-axis', choices=list('XYZ'))
    ap.add_argument('--pole', help='External pole position control')
    ap.add_argument('--swivel', help='Base rotation control')
    ap.add_argument('--swivel-axis', choices=list('XYZ'), default='Y')
    ap.add_argument('--switch-owner', help='Bone name, @object or @data')
    ap.add_argument('--switch-property')
    ap.add_argument('--values', type=float, nargs=2, default=(0., 1.))
    ap.add_argument('--inset', type=float, default=.03)
    ap.add_argument('--degrees', type=float, default=6.)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(argv[argv.index('--')+1:])
    if a.out.suffix.lower() != '.json' or a.out.exists() or not a.out.parent.is_dir():
        ap.error('Use a new JSON path inside an existing report directory')
    if bool(a.switch_owner) != bool(a.switch_property) or bool(a.fk) != bool(a.fk_axis):
        ap.error('Supply both switch arguments and both FK arguments when applicable')
    if len(set(a.chain)) != 3 or not 0 < a.inset < 1 or not 0 < abs(a.degrees) < 180:
        ap.error('Use distinct chain bones, a fractional inset and a nonzero rotation under 180 degrees')
    if not all(map(math.isfinite, a.values)) or a.values[0] == a.values[1]:
        ap.error('The two tested settings must be finite and distinct')
    return a


def armature(label):
    obj = bpy.context.view_layer.objects.get(label)
    if not obj or obj.type != 'ARMATURE' or obj.data.pose_position != 'POSE':
        raise ValueError(f'Expected a pose armature in the active view layer: {label}')
    return obj


def rotate(p, axis, angle):
    i = 'XYZ'.index(axis)
    if p.lock_rotation[i]:
        raise ValueError(f'Rotation {axis} is locked on {p.name}')
    if p.rotation_mode == 'QUATERNION':
        if any(p.lock_rotation) or (p.lock_rotations_4d and p.lock_rotation_w):
            raise ValueError(f'Check quaternion locks on {p.name}')
        vec = Vector(tuple(int(j == i) for j in range(3)))
        p.rotation_quaternion = p.rotation_quaternion @ Quaternion(vec, angle)
    elif p.rotation_mode == 'AXIS_ANGLE':
        raise ValueError(f'Axis-angle control requires a rig-specific probe: {p.name}')
    else:
        p.rotation_euler[i] += angle


def offset(obj, p, world_delta):
    if any(p.lock_location) or p.bone.use_connect:
        raise ValueError(f'Use an independent free translation control: {p.name}')
    goal = p.matrix.copy()
    goal.translation += obj.matrix_world.to_3x3().inverted() @ world_delta
    # An empty Child Of can remain on the bone without participating in evaluation.
    # For non-local location channels the basis delta can have the right length
    # and an entirely different direction. Use Blender's rest-space conversion.
    constrained = any(c.is_valid and not c.mute and c.influence != 0 for c in p.constraints)
    if not constrained:
        local = obj.convert_space(pose_bone=p, matrix=goal, from_space='POSE', to_space='LOCAL')
    else:
        # An estimate through a fixed parent. Report the achieved input even if limited.
        local = p.matrix_basis @ p.matrix.inverted() @ goal
    p.location = local.translation
    return 'fixed_parent_estimate' if constrained else 'pose_to_local'


def delta(a, b, unit):
    q = a.to_quaternion().rotation_difference(b.to_quaternion())
    deg = math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))
    return dict(mm=(b.translation-a.translation).length*unit, degrees=deg,
                matrix_max=max(abs(x-y) for row, other in zip(a, b) for x, y in zip(row, other)))


def main():
    a = arguments()
    rig = armature(a.rig)
    dst = armature(a.output_rig or a.rig)
    inputs = rig.pose.bones
    controls = [inputs[n] for n in (a.ik, a.fk, a.pole, a.swivel) if n]
    if len({p.name for p in controls}) != len(controls):
        raise ValueError('Give each input a distinct role')
    outputs = list(dict.fromkeys(a.chain+a.watch))
    for n in outputs:
        if n not in dst.pose.bones:
            raise ValueError(f'Unknown output {n}')
    scene = bpy.context.scene
    units = scene.unit_settings
    factor = units.scale_length*1000
    graph = bpy.context.evaluated_depsgraph_get()
    layer = bpy.context.view_layer
    owner = None
    prop = a.switch_property
    original = None
    values = [None]
    if a.switch_owner:
        if a.switch_owner == '@data' and sum(o.data == rig.data for o in bpy.data.objects
                                             if o.type == 'ARMATURE') != 1:
            raise ValueError('Shared armature data affects multiple rigs')
        owner = {'@object': rig, '@data': rig.data}.get(a.switch_owner)
        if owner is None:
            owner = inputs[a.switch_owner]
        original = owner[prop]
        if type(original) not in (int, float, bool):
            raise ValueError('The switch must be an existing numeric custom property')
        meta = owner.id_properties_ui(prop).as_dict()
        values = [type(original)(v) for v in a.values]
        if any(v != raw or not meta.get('min', -math.inf) <= v <= meta.get('max', math.inf)
               for v, raw in zip(values, a.values)):
            raise ValueError('The requested settings exceed the original type or range')
    original_pose = {p.name: (tuple(p.location), tuple(p.rotation_euler),
                              tuple(p.rotation_quaternion), tuple(p.scale)) for p in controls}

    def update():
        rig.update_tag()
        layer.update()

    def restore(value):
        for p in controls:
            p.location, p.rotation_euler, p.rotation_quaternion, p.scale = original_pose[p.name]
        if owner is not None:
            owner[prop] = value
        for _ in range(3):
            update()

    def matrices():
        evaluated = dst.evaluated_get(graph)
        return {n: evaluated.matrix_world @ evaluated.pose.bones[n].matrix for n in outputs}

    def control_matrix(p):
        obj = rig.evaluated_get(graph)
        return obj.matrix_world @ obj.pose.bones[p.name].matrix

    def displacement(start, end):
        return {n: delta(start[n], end[n], factor) for n in outputs}

    def snapshot():
        return {(o.name, p.name): o.matrix_world @ p.matrix for o in
                [obj.evaluated_get(graph) for obj in dict.fromkeys([rig, dst])]
                for p in o.pose.bones}

    def inward():
        chain = matrices()
        s, _, t = (chain[n].translation for n in a.chain)
        if (s-t).length < 1.e-8:
            raise ValueError('The start and end coincide')
        return (s-t)*a.inset

    def probe(kind, label, value):
        restore(value)
        if owner is not None and owner[prop] != value:
            raise ValueError('The requested switch did not hold after evaluation')
        if kind in ('pole', 'swivel'):
            offset(rig, inputs[a.ik], inward())
            for _ in range(3):
                update()
        p = inputs[label]
        reference = matrices()
        start = control_matrix(p)
        s, m, t = (reference[n].translation for n in a.chain)
        length = (m-s).length+(t-m).length
        rec = dict(input=kind, control=label, reference_length_mm=length*factor)
        angle = math.radians(a.degrees)
        if kind in ('ik', 'pole'):
            if kind == 'ik':
                request = inward()
            else:
                axis = (t-s).normalized()
                if axis.length < .5 or (m-s).cross(axis).length <= length*1.e-4:
                    return dict(rec, skipped='Undefined or near-straight bend plane')
                v = start.translation-s
                request = Matrix.Rotation(angle, 3, axis) @ v-v
                if request.length < length*1.e-6:
                    return dict(rec, skipped='Pole lies on the limb axis')
            rec['requested_world_mm'] = list(request*factor)
            rec['use_local_location'] = p.bone.use_local_location
            rec['translation_mapping'] = offset(rig, p, request)
        else:
            rec['axis'] = a.fk_axis if kind == 'fk' else a.swivel_axis
            rec['requested_degrees'] = a.degrees
            rotate(p, rec['axis'], angle)
        poses = []
        for _ in range(3):
            update()
            poses.append(matrices())
        final = control_matrix(p)
        rec['input_measured'] = delta(start, final, factor)
        rec['input_world_mm'] = list((final.translation-start.translation)*factor)
        if 'requested_world_mm' in rec:
            actual = final.translation-start.translation
            rec['input_vector_error_mm'] = (actual-request).length*factor
            rec['input_direction_error_deg'] = (
                math.degrees(math.atan2(actual.cross(request).length, actual.dot(request)))
                if actual.length and request.length else None)
        rec['passes'] = [displacement(reference, state) for state in poses]
        rec['last_change'] = displacement(poses[-2], poses[-1])
        rec['end_world_mm'] = list((poses[-1][a.chain[-1]].translation-t)*factor)
        restore(value)
        return rec

    for _ in range(3):
        update()
    before = snapshot()
    result = dict(schema='daps.character-controls.limb.1', blender=bpy.app.version_string,
                  frame=scene.frame_current, conversion_mm_per_unit=factor, unit_system=units.system,
                  rig=rig.name, output_rig=dst.name, chain=a.chain, watch=a.watch,
                  owner=a.switch_owner, property=prop, original_value=original, modes=[],
                  scope='Data-channel test in memory. Check all three passes, guards and resets. '
                        'No claims about viewport access, matching, skin quality or animation.')
    try:
        for value in values:
            restore(value)
            exposed = {p.name: bool(rig in bpy.context.selectable_objects and
                                    not getattr(p, 'hide', p.bone.hide) and not p.bone.hide_select and
                                    (not p.bone.collections or any(g.is_visible_effectively
                                                                   for g in p.bone.collections)))
                       for p in controls}
            mode = dict(setting=value, tests=[], exposed=exposed)
            result['modes'].append(mode)
            for kind, label in [('ik', a.ik), ('fk', a.fk), ('pole', a.pole), ('swivel', a.swivel)]:
                if label:
                    mode['tests'].append(probe(kind, label, value))
            restore(original)
            after = snapshot()
            changes = {k: delta(m, after[k], factor) for k, m in before.items()}
            mode['reset_max'] = {field: max(v[field] for v in changes.values())
                                 for field in ('mm', 'degrees', 'matrix_max')}
            mode['reset_worst'] = list(max(changes, key=lambda k: changes[k]['matrix_max']))
    finally:
        restore(original)
    data = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    with a.out.open('x', encoding='utf-8') as stream:
        stream.write(data)
    print('DAPS limb probe', rig.name, len(values), 'settings')


if __name__ == '__main__':
    main()
