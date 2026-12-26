"""Add a neutral group translation handle to independent IK targets on a saved copy."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def require(condition, message):
    if not condition:
        raise ValueError(message)


def snapshot(rig):
    bpy.context.view_layer.update()
    return {b.name: b.matrix.copy() for b in rig.pose.bones}


def main():
    flags, argv = sys.argv[:sys.argv.index('--')], sys.argv[sys.argv.index('--') + 1:]
    require(bpy.app.background and '--disable-autoexec' in flags and '--offline-mode' in flags
            and bpy.data.filepath, 'Use an offline background process, autoexec off, with a saved file')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rig', required=True)
    p.add_argument('--name', required=True, help='Unique name for the new offset control')
    p.add_argument('--targets', nargs='+', required=True, help='Exact names of existing root IK targets')
    p.add_argument('--at', type=float, nargs=3, required=True, help='Handle position in armature space')
    p.add_argument('--size', type=float, required=True, help='Display scale in armature units')
    p.add_argument('--out', type=Path, required=True, help='New .blend file')
    a = p.parse_args(argv)
    out = a.out.absolute()
    require(out.suffix.lower() == '.blend' and out.parent.is_dir() and out == out.resolve()
            and not out.exists() and not out.is_symlink(), 'Choose an unused local .blend filename')
    require(a.name.strip() and len(a.name.encode()) <= 60 and len(set(a.targets)) == len(a.targets)
            and all(math.isfinite(v) for v in (*a.at, a.size)) and a.size > 0, 'Invalid name, targets or size')
    rig = bpy.context.view_layer.objects.get(a.rig)
    require(rig and rig.type == 'ARMATURE' and rig.visible_get() and not rig.hide_select and
            rig in bpy.context.selectable_objects and
            not (rig.library or rig.override_library or rig.data.library or rig.data.override_library)
            and rig.data.users == 1 and rig.data.pose_position == 'POSE', 'Need a local visible single-user pose rig')
    require(bpy.context.mode in ('OBJECT', 'POSE') and not rig.data.bones.get(a.name)
            and not any(c.is_solo for c in rig.data.collections_all), 'Check mode, name collision or solo groups')
    goals = {c.subtarget for pb in rig.pose.bones for c in pb.constraints
             if c.type == 'IK' and c.target == rig and not c.mute and c.influence > 0}
    for key in a.targets:
        pb = rig.pose.bones.get(key)
        require(pb and key in goals and not pb.parent and not pb.bone.use_deform
                and not pb.bone.hide_select and not getattr(pb, 'hide', pb.bone.hide)
                and not any(pb.lock_location)
                and (not pb.bone.collections or any(g.is_visible_effectively for g in pb.bone.collections))
                and all(c.type in ('LIMIT_DISTANCE', 'LIMIT_LOCATION') for c in pb.constraints),
                'Expected a visible, independent, non-deforming IK target with only limits: ' + key)
    if bpy.context.mode == 'POSE':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    before = snapshot(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        edit = rig.data.edit_bones.new(a.name)
        require(edit.name == a.name, 'Handle name was changed')
        edit.head = Vector(a.at)
        edit.tail = edit.head + Vector((0, a.size, 0))
        edit.use_deform = False
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    master = rig.pose.bones[a.name]
    for group in list(master.bone.collections):
        group.unassign(master.bone)
    rig.data.collections.new('DAPS · ' + a.name).assign(master.bone)
    master.lock_rotation = master.lock_scale = (True,) * 3
    master.lock_rotations_4d = master.lock_rotation_w = True
    master.bone.color.palette = 'CUSTOM'
    master.bone.color.custom.normal = (.38, .95, .32)
    master.bone.color.custom.select = (1, .83, .21)
    master.bone.color.custom.active = (1, 1, .78)
    master['daps_handle'] = 'translation_offset'
    master['daps_targets'] = ', '.join(a.targets)
    # Reuse a widget from this rig only. The unshaped fallback is a native bone.
    widget = rig.pose.bones[a.targets[0]].custom_shape
    if widget:
        master.custom_shape = widget
        master.use_custom_shape_bone_size = False
        master.custom_shape_scale_xyz = (a.size,) * 3
    for key in a.targets:
        stack = rig.pose.bones[key].constraints
        con = stack.new('COPY_LOCATION')
        con.name = 'DAPS · ' + a.name
        con.target, con.subtarget = rig, a.name
        con.target_space, con.owner_space = 'LOCAL', 'POSE'
        con.use_offset = True
        # Apply before reach limits. The original targets keep all animation channels.
        stack.move(len(stack) - 1, 0)
    after = snapshot(rig)
    delta = max(abs(v[i][j] - after[k][i][j]) for k, v in before.items()
                for i in range(4) for j in range(4))
    require(delta <= 1e-5, 'Neutral pose changed, no file saved')
    require(all(rig.pose.bones[k].constraints[0].is_valid for k in a.targets), 'Invalid constraint')
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='DESELECT')
    rig.data.bones.active = master.bone
    if hasattr(master, 'select'):
        master.select = True
    else:
        master.bone.select = True
    require(not out.exists(), 'Output exists')
    # Background copy only. Skip desktop thumbnail caches in a disposable session.
    previous_preview = bpy.context.preferences.filepaths.file_preview_type
    try:
        bpy.context.preferences.filepaths.file_preview_type = 'NONE'
        result = bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, relative_remap=True, check_existing=True)
    finally:
        bpy.context.preferences.filepaths.file_preview_type = previous_preview
    require('FINISHED' in result, 'Could not save the copy')
    print('DAPS offset:', a.name, 'targets:', len(a.targets), 'neutral matrix max delta:', delta)


if __name__ == '__main__':
    main()
