"""Run with Blender -b --factory-startup --disable-autoexec --offline-mode --python-exit-code 2 -P tests/check_physics.py."""
import json
import os
from pathlib import Path
import sys
import tempfile

import bpy

extra = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if extra and (len(extra) != 2 or extra[0] != '--skills'):
    raise ValueError('Expected --skills PATH or no arguments')
base = Path(extra[1]).resolve(strict=True) if extra else Path(__file__).resolve().parents[1]/'skills'
sys.dont_write_bytecode = True
sys.path.insert(0, str(base/'daps/scripts'))
sys.path.insert(0, str(base/'daps-physics-tuning/scripts'))
import bus
import physics_tune as tuning


def require(value, msg):
    if not value:
        raise AssertionError(msg)


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Expected rejection')


def build(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 24
    scene.render.fps = 24
    scene.gravity = (0, 0, -9.81)
    # A hinged physical proxy, driven by gravity. No animation on the simulated geometry.
    for name, loc, mode in [('Anchor', (0, 0, 2), 'PASSIVE'), ('Charm', (1, 0, 2), 'ACTIVE')]:
        bpy.ops.mesh.primitive_cube_add(size=0.2, location=loc)
        x = bpy.context.object
        x.name = name
        bpy.ops.rigidbody.object_add()
        x.rigid_body.type = mode
        x.rigid_body.collision_shape = 'BOX'
    bpy.ops.object.empty_add(location=(0, 0, 2))
    spring = bpy.context.object
    spring.name = 'Pivot'
    bpy.ops.rigidbody.constraint_add(type='GENERIC_SPRING')
    j = spring.rigid_body_constraint
    j.object1, j.object2 = scene.objects['Anchor'], scene.objects['Charm']
    for a in 'xyz':
        setattr(j, 'use_limit_lin_'+a, True)
        setattr(j, 'limit_lin_'+a+'_lower', 0)
        setattr(j, 'limit_lin_'+a+'_upper', 0)
        setattr(j, 'use_limit_ang_'+a, True)
        setattr(j, 'limit_ang_'+a+'_lower', -1.6 if a == 'y' else 0)
        setattr(j, 'limit_ang_'+a+'_upper', 1.6 if a == 'y' else 0)
    j.use_spring_ang_y = True
    j.spring_stiffness_ang_y = 3
    j.spring_damping_ang_y = 0.15
    bpy.ops.object.armature_add(location=(0, 0, 2))
    rig = bpy.context.object
    rig.name = 'Rig'
    bone = rig.pose.bones[0]
    bone.name = 'Hair.L'
    link = bone.constraints.new('DAMPED_TRACK')
    link.target = scene.objects['Charm']
    link.track_axis = 'TRACK_Y'
    # A pre-existing body action must remain unchanged.
    for frame, val in [(1, 0.), (12, .1), (24, 0.)]:
        rig.location.y = val
        rig.keyframe_insert(data_path='location', index=1, frame=frame)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=5, y_subdivisions=5, size=1., location=(4, 0, 2))
    skirt = bpy.context.object
    skirt.name = 'Skirt'
    pin = skirt.vertex_groups.new(name='Waist')
    pin.add([v.index for v in skirt.data.vertices if v.co.x < -.49], 1., 'REPLACE')
    m = skirt.modifiers.new(name='Cloth', type='CLOTH')
    m.settings.vertex_group_mass = pin.name
    m.settings.air_damping = 1.
    m.collision_settings.use_collision = True
    bpy.ops.mesh.primitive_plane_add(size=4., location=(4, 0, 1.62))
    floor = bpy.context.object
    floor.name = 'Collider'
    floor.modifiers.new(name='Collision', type='COLLISION')
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def original_data():
    scene = bpy.context.scene
    act = scene.objects['Rig'].animation_data.action
    curves = act.layers[0].strips[0].channelbags[0].fcurves
    return (
        sorted((o.name, [tuple(v.co) for v in o.data.vertices], bool(o.data.shape_keys))
               for o in scene.objects if o.type == 'MESH'),
        sorted(a.name for a in bpy.data.actions),
        [(c.data_path, c.array_index, [tuple(p.co) for p in c.keyframe_points]) for c in curves],
    )


def playback():
    sc = bpy.context.scene
    positions = []
    for frame in range(1, 16):
        sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        charm, rig, skirt = [sc.objects[name].evaluated_get(dg) for name in ('Charm', 'Rig', 'Skirt')]
        positions.append((charm.matrix_world.translation.z, rig.pose.bones[0].tail.z,
                          min((skirt.matrix_world @ v.co).z for v in skirt.data.vertices)))
    changes = [max(xs)-min(xs) for xs in zip(*positions)]
    require(min(changes) > .01, ('missing physical response', changes))
    require(min(row[2] for row in positions) > 1.59, ('cloth passed through the collider', positions))
    return positions


def run(folder):
    src = folder / 'source.blend'
    build(src)
    before = original_data()
    original = tuning.digest(src)
    baseline = playback()
    results = {}
    for kind, name, part, key, value in [
        ('bone', 'Rig', 'Hair.L', 'angular_damping', '0.72'),
        ('cloth', 'Skirt', 'Cloth', 'air_damping', '5'),
        ('body', 'Charm', '', 'linear_damping', '0.66'),
        ('joint', 'Pivot', '', 'spring_stiffness_ang_y', '15'),
    ]:
        dst = folder / kind
        args = [str(src), '--kind', kind, '--object', name] + (['--part', part] if part else [])
        info = tuning.run(args)
        require(info['execution'] == 'read_only' and key in info['settings'] and not dst.exists(), name)
        params = args + ['--set', key+'='+value, '--out', str(dst)]
        report = tuning.run(params)
        rejected(lambda: tuning.run(params))
        require(original_data() == before and tuning.digest(src) == original, 'Mesh, keys, action or original changed')
        receipt = bus.handback(dst/'report.json', src, dst/'candidate.blend')
        require(receipt['child'] == 'daps-physics-tuning' and receipt['status'] == 'needs_playback_review'
                and receipt['signoff'] is None and report['summary']['parameter'] == key, 'Wrong handback')
        trial = playback()
        axis = {'cloth': 2, 'bone': 1}.get(kind, 0)
        delta = max(abs(b[axis]-t[axis]) for b, t in zip(baseline, trial))
        require(delta > 1e-6, ('solver did not respond to tuning', kind, delta))
        results[kind] = round(delta, 7)
        with (dst/'samples.json').open('a', encoding='utf-8') as stream:
            stream.write(' ')
        rejected(lambda: bus.handback(dst/'report.json', src, dst/'candidate.blend'))
    for key in ['spring_stiffness_ang_x=10', 'limit_ang_y_lower=2', 'spring_damping_ang_y=nan', 'bad=1']:
        rejected(lambda: tuning.run(args + ['--set', key, '--out', str(folder/'wrong')]))
    rejected(lambda: tuning.run([str(src), '--kind', 'bone', '--object', 'Rig', '--part', 'wrong']))
    rejected(lambda: tuning.run([str(src), '--kind', 'body', '--object', 'Anchor']))
    require(not (folder/'wrong').exists() and tuning.digest(src) == original, 'Invalid edits or source change')
    print('DAPS_PHYSICS', json.dumps(dict(max_delta=results, frames=len(baseline), mesh_and_action='unchanged',
                                          source='unchanged', signoff=None)))


if __name__ == '__main__':
    require(bpy.app.background and not bpy.data.filepath, 'Use a fresh background session')
    root = Path(os.environ['DAPS_TEST_ROOT']).absolute()
    require(root.resolve(strict=True) == root and root.is_dir(), 'Use a local, isolated test root')
    with tempfile.TemporaryDirectory(prefix='DAPS-physics-', dir=root) as temp:
        require(Path(temp).resolve().parent == root, 'Unexpected temporary path')
        run(Path(temp))
        bpy.ops.wm.read_factory_settings(use_empty=True)
