"""Static control inventory. Run in factory Blender with auto-execution disabled.

blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 model.blend -P inspect_controls.py -- --out new.json
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

import bpy


def name(obj):
    return obj.name if obj else None


def properties(owner):
    return sorted(k for k in owner.keys() if k != "_RNA_UI")


def motion_settings(owner):
    """Small numeric hints only. Property names do not establish switch direction."""
    return {key: owner[key] for key in properties(owner)
            if re.search(r'ik[ _.-]?fk|fk[ _.-]?ik|pole[ _.-]?(parent|vector|switch)|'
                         r'ik[ _.-]?(blend|stretch|parent)|fk[ _.-]?limb[ _.-]?follow|'
                         r'^Mha(Arm|Leg)(Ik|Stretch|Hinge)_[LR]$', key, re.I)
            and isinstance(owner[key], (int, float))}


def drivers(owner):
    animation = owner.animation_data
    if not animation:
        return []
    rows = []
    for curve in animation.drivers:
        inputs = []
        for var in curve.driver.variables:
            for target in var.targets:
                inputs.append(dict(kind=var.type, source=name(target.id),
                                   bone=target.bone_target, path=target.data_path))
        rows.append(dict(path=curve.data_path, index=curve.array_index,
                         muted=curve.mute, valid=curve.is_valid, inputs=inputs))
    return rows


def constraint(item):
    row = dict(kind=item.type, label=item.name, muted=item.mute, influence=item.influence,
               valid=item.is_valid, owner_space=item.owner_space, target_space=item.target_space,
               target=name(getattr(item, 'target', None)), bone=getattr(item, 'subtarget', ''))
    if item.type == 'IK':
        row.update(pole_target=name(item.pole_target), pole_bone=item.pole_subtarget,
                   pole_angle_rad=item.pole_angle, chain_length=item.chain_count,
                   stretch=item.use_stretch)
    if item.type == 'SPLINE_IK':
        curve = item.target
        row.update(chain_length=item.chain_count, curve_type=getattr(curve, 'type', None),
                   hooks=[dict(object=name(m.object), bone=m.subtarget, enabled=m.show_viewport)
                          for m in getattr(curve, 'modifiers', ()) if m.type == 'HOOK'],
                   candidate=bool(item.is_valid and not item.mute and item.influence > 0 and
                                  curve and curve.type == 'CURVE' and curve.data.splines),
                   even_divisions=item.use_even_divisions, chain_offset=item.use_chain_offset,
                   y_scale=item.y_scale_mode, xz_scale=item.xz_scale_mode)
    if item.type == 'ARMATURE':
        row['targets'] = [dict(target=name(t.target), bone=t.subtarget, weight=t.weight)
                          for t in item.targets]
    return row


def armature(obj):
    layer = bpy.context.view_layer
    in_layer = layer.objects.get(obj.name) == obj
    shown = in_layer and obj.visible_get(view_layer=layer)
    can_select = bool(shown and not obj.hide_select and obj in bpy.context.selectable_objects)
    groups = getattr(obj.data, 'collections_all', ())
    collections = [dict(name=g.name, parent=name(g.parent), visible=g.is_visible,
                        effective=g.is_visible_effectively, solo=g.is_solo) for g in groups]
    bones = []
    for pose in obj.pose.bones:
        bone = pose.bone
        pose_hidden = getattr(pose, 'hide', bone.hide)
        visible = not pose_hidden and (not bone.collections or any(
            c.is_visible_effectively for c in bone.collections))
        locks = dict(location=list(pose.lock_location), rotation=list(pose.lock_rotation),
                     scale=list(pose.lock_scale), rotation_w=pose.lock_rotation_w,
                     rotation_4d=pose.lock_rotations_4d)
        shape = pose.custom_shape
        scale = list(pose.custom_shape_scale_xyz)
        zero_size = max(map(abs, scale)) < 1.e-7
        color = pose.color if pose.color.palette != 'DEFAULT' else bone.color
        potential = bool(shape and can_select and visible and not zero_size
                         and not bone.hide_select and not obj.hide_select
                         and obj.data.show_bone_custom_shapes)
        bones.append(dict(name=pose.name, parent=name(pose.parent), deform=bone.use_deform,
                          groups=[g.name for g in bone.collections], visible_in_rig=visible,
                          selection_locked=bone.hide_select, locks=locks, connected=bone.use_connect,
                          hidden_in_pose=pose_hidden, hidden_in_data=bone.hide,
                          segments=bone.bbone_segments,
                          handles=[name(bone.bbone_custom_handle_start), name(bone.bbone_custom_handle_end)],
                          handle_types=[bone.bbone_handle_type_start, bone.bbone_handle_type_end],
                          shape=name(pose.custom_shape), shape_transform=name(pose.custom_shape_transform),
                          shape_type=shape.type if shape else None,
                          empty_shape=shape.empty_display_type if shape and shape.type == 'EMPTY' else None,
                          shape_scale=scale, shape_translation=list(pose.custom_shape_translation),
                          shape_rotation_xyz=list(pose.custom_shape_rotation_euler),
                          use_bone_size=pose.use_custom_shape_bone_size, zero_shape_scale=zero_size,
                          potential_handle=potential, palette=color.palette,
                          normal_color=list(color.custom.normal) if color.palette == 'CUSTOM' else None,
                          local_location=bone.use_local_location, rotation_mode=pose.rotation_mode,
                          properties=properties(pose), motion_settings=motion_settings(pose),
                          constraints=[constraint(c) for c in pose.constraints]))
    links = drivers(obj)
    data_links = drivers(obj.data)
    summary = dict(bones=len(bones), deform=sum(b['deform'] for b in bones),
                   custom_shapes=sum(bool(b['shape']) for b in bones),
                   shape_objects=len({b['shape'] for b in bones if b['shape']}),
                   visible_shapes=sum(bool(b['shape']) and b['visible_in_rig'] for b in bones),
                   zero_scale_shapes=sum(bool(b['shape']) and b['zero_shape_scale'] for b in bones),
                   potential_handles=sum(b['potential_handle'] for b in bones),
                   invalid_constraints=sum(not c['valid'] for b in bones for c in b['constraints']),
                   property_bones=sum(bool(b['properties']) for b in bones),
                   driver_channels=len(links) + len(data_links),
                   constraints=Counter(c['kind'] for b in bones for c in b['constraints']))
    return dict(name=obj.name, summary=summary, properties=properties(obj),
                in_view_layer=in_layer, visible_in_view_layer=shown, pose_position=obj.data.pose_position,
                motion_settings=motion_settings(obj), data_motion_settings=motion_settings(obj.data),
                data_properties=properties(obj.data), object_drivers=links, data_drivers=data_links,
                selection_locked=obj.hide_select, hidden_viewport=obj.hide_viewport,
                selectable_in_context=can_select,
                show_shapes=obj.data.show_bone_custom_shapes, collections=collections, bones=bones,
                ik_solver=obj.pose.ik_solver,
                selection_sets=[g.name for g in getattr(obj, 'selection_sets', ())])


def main():
    flags = sys.argv[1:sys.argv.index('--')] if '--' in sys.argv else []
    if (not bpy.app.background or '--disable-autoexec' not in flags or '--offline-mode' not in flags
            or bpy.context.preferences.filepaths.use_scripts_auto_execute
            or getattr(bpy.app, "online_access", False)):
        raise SystemExit("Use --background --disable-autoexec --offline-mode before the input file")
    if not bpy.data.filepath:
        raise SystemExit("An open .blend is required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args(sys.argv[sys.argv.index('--') + 1:]).out
    if out.suffix.lower() != '.json':
        parser.error('Choose a new JSON filename')
    if out.exists() or not out.parent.is_dir():
        parser.error('Choose a new file in an existing report directory')
    bpy.context.view_layer.update()
    report = dict(schema='daps.character-controls.inventory.1', blender=bpy.app.version_string,
                  view_layer=bpy.context.view_layer.name, autoexec_fail=bpy.app.autoexec_fail,
                  unit_system=bpy.context.scene.unit_settings.system,
                  scale_length=bpy.context.scene.unit_settings.scale_length,
                  source=Path(bpy.data.filepath).name, frame=bpy.context.scene.frame_current,
                  scope='Static evidence only. Rig visibility excludes object and view layer filters. '
                        'Potential handles also check the view layer, locks on selection, widget display '
                        'and zero size. Occlusion, local views, selection and actual response require tests.',
                  rigs=[armature(o) for o in bpy.data.objects if o.type == 'ARMATURE' and o.pose],
                  shape_keys=[dict(name=k.name, drivers=drivers(k)) for k in bpy.data.shape_keys
                              if k.animation_data and k.animation_data.drivers])
    data = json.dumps(report, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    with out.open('x', encoding='utf-8') as stream:
        stream.write(data)
    print('DAPS controls', len(report['rigs']), 'rigs')


if __name__ == '__main__':
    main()
