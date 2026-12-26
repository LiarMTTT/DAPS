"""Optional session picker. Run this trusted file on a working copy, then use Pose > N > DAPS.
No scene save, key insertion, add-on installation or asset script is required.
"""
import json
from pathlib import Path

import bpy
from bpy.props import EnumProperty, StringProperty
from bpy_extras.io_utils import ExportHelper, ImportHelper

# Names denote the character's sides, independent of the viewing direction.
LAYOUT = (('face', 'gaze'), ('head', 'chest'), ('arm.R', 'hips', 'arm.L'),
          ('hand.R', 'root', 'hand.L'), ('leg.R', 'prop', 'leg.L'),
          ('foot.R', 'extra', 'foot.L'))
SLOTS = tuple(s for row in LAYOUT for s in row)
LABELS = ('Face 脸', 'Eyes 注视', 'Head 头', 'Chest 胸', 'R Arm 右臂', 'COG 重心', 'L Arm 左臂',
          'R Hand 右手', 'Root 根', 'L Hand 左手', 'R Leg 右腿', 'Prop 道具', 'L Leg 左腿',
          'R Foot 右脚', 'Extra 附属', 'L Foot 左脚')
ITEMS = [(s, label, s) for s, label in zip(SLOTS, LABELS)]
_SESSIONS = {}


def active(context):
    obj = context.active_object
    if (context.mode != 'POSE' or not obj or obj.type != 'ARMATURE' or obj.data.pose_position != 'POSE'
            or len(context.objects_in_mode) != 1 or obj.hide_select or not obj.visible_get()
            or obj not in context.selectable_objects):
        raise ValueError('Use Pose Mode with a single visible rig')
    return obj


def session(obj):
    # session_uid changes across loads, even if another rig has the same name.
    key = (obj.session_uid, obj.data.session_uid)
    return _SESSIONS.setdefault(key, dict(groups={}, saved=None))


def selectable(p):
    b = p.bone
    return (not getattr(p, 'hide', b.hide) and not b.hide_select and
            (not b.collections or any(c.is_visible_effectively for c in b.collections)))


def selection_flag(p):
    return p if hasattr(p, 'select') else p.bone


def selected(obj):
    marked = [p for p in obj.pose.bones if selection_flag(p).select]
    masked = [p.name for p in marked if not selectable(p)]
    if masked:
        raise ValueError('Clear hidden or locked selections first / 请先清理隐藏或禁选项 ' + masked[0])
    return [p.name for p in marked]


def verify(obj, names, *, hidden=False):
    if not isinstance(names, list) or not names or not all(isinstance(n, str) and n for n in names):
        raise ValueError('Expected a non-empty list of bone names')
    if len(set(names)) != len(names):
        raise ValueError('Duplicate bone names')
    for n in names:
        p = obj.pose.bones.get(n)
        if not p:
            raise ValueError('Missing bone / 缺少骨 ' + n)
        if not hidden and not selectable(p):
            raise ValueError('Hidden or locked / 隐藏或禁选 ' + n)
    return names


def mirror(obj, names):
    flipped = []
    for n in verify(obj, names):
        m = bpy.utils.flip_name(n)
        if m == n or bpy.utils.flip_name(m) != n:
            raise ValueError('No reversible side name / 无法识别左右 ' + n)
        flipped.append(m)
    return verify(obj, flipped)


def pick(obj, names, extend=False):
    # Validate the whole group before changing even one selection flag.
    names = verify(obj, names)
    initial = selected(obj)
    previous_active = obj.data.bones.active
    target = set(names)
    if extend:
        target.update(initial)

    def apply(group, focus):
        for p in obj.pose.bones:
            if selectable(p):
                selection_flag(p).select = p.name in group
        obj.data.bones.active = focus

    try:
        apply(target, obj.data.bones[names[0]])
        if set(selected(obj)) != target:
            raise RuntimeError('Selection was not applied as requested')
    except Exception:
        apply(set(initial), previous_active)
        raise


def assign(obj, slot):
    if slot not in SLOTS:
        raise ValueError('Unknown slot')
    session(obj)['groups'][slot] = verify(obj, selected(obj))


def profile(obj):
    return dict(schema='daps-picker/1', groups=session(obj)['groups'].copy())


def load_profile(obj, data):
    if (not isinstance(data, dict) or set(data) != {'schema', 'groups'} or
            data['schema'] != 'daps-picker/1' or not isinstance(data['groups'], dict)
            or not data['groups'] or set(data['groups']) - set(SLOTS)):
        raise ValueError('Expected a DAPS picker v1 group file')
    # A switch can temporarily hide a valid group. Recheck visibility at click time.
    validated = {k: verify(obj, v, hidden=True) for k, v in data['groups'].items()}
    session(obj)['groups'] = validated


def transforms(p):
    rot = {'QUATERNION': 'rotation_quaternion', 'AXIS_ANGLE': 'rotation_axis_angle'}.get(
        p.rotation_mode, 'rotation_euler')
    return {k: tuple(getattr(p, k)) for k in ('location', rot, 'scale')}


def frame_key(scene):
    return (scene.session_uid, scene.frame_current, scene.frame_subframe, scene.frame_current_final)


def rest_key(p):
    b = p.bone
    return (b.parent.name if b.parent else None, b.use_connect, b.length,
            tuple(value for row in b.matrix_local for value in row))


def remember(context, obj):
    names = verify(obj, selected(obj))
    session(obj)['saved'] = (frame_key(context.scene),
                              {n: (obj.pose.bones[n].rotation_mode, transforms(obj.pose.bones[n]),
                                   rest_key(obj.pose.bones[n]))
                               for n in names})


def restore(context, obj):
    saved = session(obj)['saved']
    if not saved or saved[0] != frame_key(context.scene):
        raise ValueError('Capture on this frame first / 请先在本帧记录')
    if obj.library or obj.override_library or context.scene.tool_settings.use_keyframe_insert_auto:
        raise ValueError('Use a local working copy with Auto Key off')
    data = saved[1]
    names = verify(obj, selected(obj))
    if set(names) != set(data):
        raise ValueError('Reselect exactly the captured controls / 重新选回记录时的控件')
    changes = []
    for n in names:
        p = obj.pose.bones[n]
        mode, original, rest = data[n]
        if rest_key(p) != rest:
            raise ValueError('Rest bone changed. Capture again: ' + n)
        if p.rotation_mode != mode:
            raise ValueError('Rotation mode changed: ' + n)
        for attr, current in transforms(p).items():
            if current == original[attr]:
                continue
            if attr == 'rotation_axis_angle':
                raise ValueError('Review axis-angle control manually: ' + n)
            if attr == 'rotation_quaternion':
                if any(p.lock_rotation) or (p.lock_rotations_4d and p.lock_rotation_w):
                    raise ValueError('Quaternion component locked: ' + n)
            else:
                mask = p.lock_rotation if attr == 'rotation_euler' else getattr(p, 'lock_' + attr)
                if ((attr == 'location' and p.bone.use_connect) or
                        any(lock and x != y for lock, x, y in zip(mask, current, original[attr]))):
                    raise ValueError('Changed locked channel: ' + n)
            changes.append((p, attr, current, original[attr]))
    try:
        for p, attr, _, new in changes:
            setattr(p, attr, new)
        context.view_layer.update()
        # A coupled channel can change after evaluation even when it was initially equal.
        for n, (_, original, _) in data.items():
            current = transforms(obj.pose.bones[n])
            if any(not abs(x-y) <= 1e-6 for attr in original
                   for x, y in zip(current[attr], original[attr])):
                raise ValueError('Driven input did not restore: ' + n)
    except Exception:
        for p, attr, old, _ in changes:
            setattr(p, attr, old)
        context.view_layer.update()
        raise


class DAPS_OT_group(bpy.types.Operator):
    bl_idname = 'daps.control_group'
    bl_label = 'Picker'
    bl_description = 'Click to select, Shift-click to extend / 单击选择，Shift 加选'
    bl_options = {'UNDO'}
    slot: StringProperty()
    extend: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE'})

    def invoke(self, context, event):
        self.extend = event.shift
        return self.execute(context)

    def execute(self, context):
        try:
            obj = active(context)
            if self.slot == '@assign':
                assign(obj, context.window_manager.daps_picker_slot)
            elif self.slot == '@mirror':
                pick(obj, mirror(obj, selected(obj)), self.extend)
            elif self.slot == '@store':
                remember(context, obj)
            elif self.slot == '@restore':
                restore(context, obj)
            else:
                pick(obj, session(obj)['groups'].get(self.slot, []), self.extend)
        except (RuntimeError, ValueError, TypeError) as e:
            self.report({'WARNING'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


class DAPS_OT_read_groups(bpy.types.Operator, ImportHelper):
    bl_idname = 'daps.read_groups'
    bl_label = 'Read groups / 读分组'
    filename_ext = '.json'
    filter_glob: StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, context):
        try:
            path = Path(self.filepath)
            if path.suffix.lower() != '.json' or not path.is_file() or path.stat().st_size > 1_000_000:
                raise ValueError('Expected a small JSON file')
            load_profile(active(context), json.loads(path.read_text('utf-8-sig')))
        except (ValueError, OSError, TypeError, RecursionError) as e:
            self.report({'WARNING'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


class DAPS_OT_write_groups(bpy.types.Operator, ExportHelper):
    bl_idname = 'daps.write_groups'
    bl_label = 'New group file / 新存分组'
    filename_ext = '.json'
    filter_glob: StringProperty(default='*.json', options={'HIDDEN'})

    def execute(self, context):
        try:
            path = Path(self.filepath)
            data = profile(active(context))
            if path.suffix.lower() != '.json' or not data['groups']:
                raise ValueError('Assign a group first and use a new .json path')
            with path.open('x', encoding='utf-8') as fp:
                json.dump(data, fp, ensure_ascii=False, indent=2)
        except (ValueError, OSError, TypeError) as e:
            self.report({'WARNING'}, str(e))
            return {'CANCELLED'}
        return {'FINISHED'}


class DAPS_PT_picker(bpy.types.Panel):
    bl_label = 'Controls · 角色控件'
    bl_idname = 'DAPS_PT_picker'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'DAPS'

    @classmethod
    def poll(cls, context):
        return context.mode == 'POSE' and context.active_object is not None

    def draw(self, context):
        ui = self.layout
        try:
            obj = active(context)
        except ValueError as e:
            ui.label(text=str(e))
            return
        state = session(obj)
        ui.label(text=obj.name, icon='ARMATURE_DATA')
        row = ui.row(align=True)
        row.prop(context.window_manager, 'daps_picker_slot', text='')
        row.operator('daps.control_group', text='Assign 绑定选择').slot = '@assign'
        box = ui.box()
        for slots in LAYOUT:
            row = box.row(align=True)
            for slot in slots:
                cell = row.row(align=True)
                cell.enabled = slot in state['groups']
                cell.operator('daps.control_group', text=LABELS[SLOTS.index(slot)]).slot = slot
        ui.operator('daps.control_group', text='Mirror selection 镜像选控').slot = '@mirror'
        row = ui.row(align=True)
        row.operator('daps.control_group', text='Capture 记录').slot = '@store'
        reset = row.row(align=True)
        reset.enabled = bool(state['saved'])
        reset.operator('daps.control_group', text='Restore 恢复').slot = '@restore'
        ui.label(text='L/R = character side · 角色自身左右')
        ui.label(text='Local transforms only · 仅本帧变换')
        row = ui.row(align=True)
        row.operator('daps.read_groups', text='Load 载入')
        row.operator('daps.write_groups', text='Save as 另存')


CLASSES = (DAPS_OT_group, DAPS_OT_read_groups, DAPS_OT_write_groups, DAPS_PT_picker)


def register():
    if hasattr(bpy.types, 'DAPS_PT_picker'):
        raise RuntimeError('Picker already active / 面板已启用')
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.daps_picker_slot = EnumProperty(items=ITEMS, default='hand.L')


def unregister():
    del bpy.types.WindowManager.daps_picker_slot
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    _SESSIONS.clear()


if __name__ == '__main__':
    register()
