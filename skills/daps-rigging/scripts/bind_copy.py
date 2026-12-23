"""Build a new FK control rig and its constrained deform armature on an unbound Blender work copy.
No file I/O. The caller supplies explicit per-vertex weights and saves to a fresh path after inspection.
"""
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector, Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_contract import need, validate_weights


def activate(obj):
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def roll_reference(b):
    direction = (Vector(b['tail']) - Vector(b['head'])).normalized()
    if 'axis' in b:
        return Vector(b['axis']).normalized()
    return Vector((0, 0, 1) if abs(direction.z) < .9 else (0, -1, 0))


def _armature(title, spec, controls):
    data = bpy.data.armatures.new(title)
    ob = bpy.data.objects.new(title, data)
    bpy.context.scene.collection.objects.link(ob)
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        for record in spec:
            bone = data.edit_bones.new(record['name'])
            need(bone.name == record['name'], 'Blender renamed a bone')
            bone.head, bone.tail = record['head'], record['tail']
            if record['parent']:
                bone.parent = data.edit_bones[record['parent']]
            bone.use_connect = False
            bone.align_roll(roll_reference(record))
            bone.use_deform = not controls and record['role'] == 'deform'
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    data.display_type = 'STICK' if controls else 'OCTAHEDRAL'
    ob.show_in_front = controls
    collections = {}
    for rec in spec:
        bone = data.bones[rec['name']]
        group = rec['group']
        if group not in collections:
            collections[group] = data.collections.new(group)
        for coll in list(bone.collections):
            coll.unassign(bone)
        collections[group].assign(bone)
        bone['daps_side'] = rec['side']
        bone['daps_role'] = 'control' if controls else rec['role']
        pose = ob.pose.bones[bone.name]
        pose.rotation_mode = 'QUATERNION'
        if controls:
            pose.lock_scale = (True, True, True)
            bone.color.palette = 'CUSTOM'
            custom = bone.color.custom
            custom.normal = {0:(1.,.74,.16), 1:(.06,.76,1.), -1:(1.,.31,.45)}[rec['side']]
            custom.select = (1.,.87,.3)
            custom.active = (1.,1.,.78)
    return ob


def _widget(title, kind, collection):
    # Wire widgets are editor-only objects. Never include their collection in a mesh export.
    pts, segments = [], []
    for plane in (0, 1) if kind == 'ball' else (0,):
        count = 4 if kind == 'diamond' else 32
        base = len(pts)
        for j in range(count):
            t = 2 * math.pi * j / count
            x, z = math.cos(t), math.sin(t)
            pts.append((x, 0, z) if plane == 0 else (0, x, z))
            segments.append((base+j, base+(j+1) % count))
    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(pts, segments, [])
    mesh.update()
    ob = bpy.data.objects.new(title, mesh)
    collection.objects.link(ob)
    ob.hide_render = True
    ob.hide_select = True
    ob.hide_set(True)
    return ob


def bind(obj, spec, weights, *, prefix='DAPS', max_influences=4, widgets=True):
    """Create a single mesh binding. Rest positions use an identity world frame, in Blender units."""
    need(bpy.app.background and '--factory-startup' in sys.argv and '--disable-autoexec' in sys.argv
         and '--offline-mode' in sys.argv, 'use a separate offline background process')
    need(obj.type == 'MESH' and obj.mode == 'OBJECT' and obj.data.users == 1
         and not obj.library and not obj.data.library, 'single-user local mesh required')
    need(not obj.modifiers and not obj.parent and not obj.constraints and not obj.animation_data,
         'provide an unbound work copy, do not replace existing rig')
    need(all(abs(obj.matrix_world[i][j] - float(i == j)) < 1.e-7 for i in range(4) for j in range(4)),
         'explicit identity mesh transform required')
    need(not obj.data.shape_keys, 'shape keys need a separate, mapped workflow')
    validate_weights(spec, weights, len(obj.data.vertices), max_influences)
    need(not set(obj.vertex_groups.keys()).intersection(b['name'] for b in spec),
         'group collision, preserve existing weights')
    titles = [prefix + suffix for suffix in (' CTRL', ' DEF')]
    need(all(not bpy.data.objects.get(name) and len(name.encode()) <= 60 for name in titles),
         'choose a unique, short rig name')
    ctrl = _armature(titles[0], spec, True)
    deform = _armature(titles[1], spec, False)
    if widgets:
        collection = bpy.data.collections.new(prefix+' widgets')
        bpy.context.scene.collection.children.link(collection)
        collection.hide_render = True
        shapes = {k:_widget(prefix+' '+k, k, collection) for k in ('ring','ball','diamond')}
    groups = {}
    for bone in spec:
        name = bone['name']
        if widgets:
            pose = ctrl.pose.bones[name]
            scale = bone.get('radius', max(.0001, pose.bone.length * .22))
            pose.custom_shape = shapes[bone.get('widget','ring')]
            pose.use_custom_shape_bone_size = False
            pose.custom_shape_scale_xyz = (scale, scale, scale)
        c = deform.pose.bones[name].constraints.new('COPY_TRANSFORMS')
        c.name = 'CTRL to DEF'
        c.target = ctrl
        c.subtarget = name
        c.owner_space = 'WORLD'
        c.target_space = 'WORLD'
        c.mix_mode = 'REPLACE'
        if bone['role'] == 'deform':
            groups[name] = obj.vertex_groups.new(name=name)
    singles = {name:[] for name in groups}
    for i, row in enumerate(weights):
        for name, value in row.items():
            if value == 1.:
                singles[name].append(i)
            else:
                groups[name].add([i], value, 'REPLACE')
    for name, vertices in singles.items():
        if vertices:
            groups[name].add(vertices, 1., 'REPLACE')
    obj.parent = deform
    obj.matrix_parent_inverse = Matrix.Identity(4)
    mod = obj.modifiers.new(prefix+' Skin','ARMATURE')
    mod.object = deform
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    mod.use_deform_preserve_volume = False
    deform.hide_set(True)
    activate(ctrl)
    bpy.context.view_layer.update()
    return ctrl, deform
