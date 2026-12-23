"""Inspect an existing Blender solver or change one live parameter in a new .blend copy."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys


BODY = ('mass', 'linear_damping', 'angular_damping', 'friction', 'restitution', 'collision_margin')
CLOTH = ('mass', 'air_damping', 'bending_stiffness', 'bending_damping', 'tension_stiffness', 'quality')
CONTACT = ('distance_min', 'self_distance_min', 'collision_quality')
JOINT = tuple(name for a in 'xyz' for name in (
    'spring_stiffness_ang_'+a, 'spring_damping_ang_'+a, 'limit_ang_'+a+'_lower', 'limit_ang_'+a+'_upper'))
PARAMETERS = {'cloth': CLOTH + CONTACT, 'bone': BODY, 'body': BODY, 'joint': JOINT}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as dst:
        json.dump(value, dst, ensure_ascii=False, allow_nan=False, indent=2)
        dst.write('\n')
    return digest(path)


def local(obj):
    need(obj and not obj.library and not obj.override_library and obj.is_editable,
         'Select a local, editable target on the active scene')


def in_world(world, obj):
    return world.collection and world.collection.all_objects.get(obj.name) == obj and obj.rigid_body


def resolve(scene, kind, name, part=''):
    """Resolve an exact bone proxy, cloth modifier, active body or spring joint. Never guess by name."""
    obj = scene.objects.get(name)
    local(obj)
    need(kind in PARAMETERS and bool(part) == (kind in ('bone', 'cloth')),
         '--part is required only for a bone or cloth modifier')
    meta = dict(kind=kind, object=name, part=part, fps=scene.render.fps / scene.render.fps_base,
                unit_scale=scene.unit_settings.scale_length, gravity=list(scene.gravity))
    owners = {}
    if kind == 'cloth':
        mod = obj.modifiers.get(part)
        need(obj.type == 'MESH' and mod and mod.type == 'CLOTH' and mod.show_viewport and mod.show_render,
             'Select an enabled cloth modifier')
        settings, col, cache = mod.settings, mod.collision_settings, mod.point_cache
        pin = settings.vertex_group_mass
        need(pin and obj.vertex_groups.get(pin), 'Check the garment pin group first')
        meta.update(pins=pin, collision=col.use_collision, self_collision=col.use_self_collision)
        owners.update(dict.fromkeys(CLOTH, settings))
        if col.use_collision:
            owners['distance_min'] = col
        if col.use_self_collision:
            owners['self_distance_min'] = col
        if col.use_collision or col.use_self_collision:
            owners['collision_quality'] = col
    else:
        world = scene.rigidbody_world
        need(world and world.enabled, 'No active rigid body world')
        cache = world.point_cache
        if kind == 'bone':
            bone = obj.pose.bones.get(part) if obj.type == 'ARMATURE' else None
            need(bone, 'Select a pose bone')
            links = [c for c in bone.constraints if c.type in {'COPY_ROTATION', 'COPY_TRANSFORMS', 'DAMPED_TRACK'}
                     and not c.mute and c.enabled and c.influence > 0 and c.target]
            need(len(links) == 1, 'Expected one enabled bone constraint to a simulated body')
            link = links[0]
            obj = link.target
            local(obj)
            meta.update(proxy=obj.name, constraint=link.name, mode=link.type)
        if kind == 'joint':
            joint = obj.rigid_body_constraint
            need(joint and joint.enabled and joint.type == 'GENERIC_SPRING' and world.constraints
                 and world.constraints.all_objects.get(name) == obj, 'Select an active Generic Spring joint')
            ends = (joint.object1, joint.object2)
            need(all(o and in_world(world, o) for o in ends) and ends[0] != ends[1] and
                 any(o.rigid_body.type == 'ACTIVE' and o.rigid_body.enabled and not o.rigid_body.kinematic
                     for o in ends), 'Check joint endpoints and dynamic body')
            meta.update(endpoints=[o.name for o in ends], solver=joint.spring_type)
            for a in 'xyz':
                if getattr(joint, 'use_spring_ang_'+a):
                    owners['spring_stiffness_ang_'+a] = owners['spring_damping_ang_'+a] = joint
                if getattr(joint, 'use_limit_ang_'+a):
                    owners['limit_ang_'+a+'_lower'] = owners['limit_ang_'+a+'_upper'] = joint
        else:
            rb = in_world(world, obj)
            need(rb and rb.type == 'ACTIVE' and rb.enabled and not rb.kinematic,
                 'Target must be an active simulated body, not a kinematic driver')
            meta.update(collider=rb.collision_shape, layers=[i+1 for i, v in enumerate(rb.collision_collections) if v])
            owners.update(dict.fromkeys(BODY, rb))
            if not rb.use_margin:
                del owners['collision_margin']
    meta.update(cache_start=cache.frame_start, cache_end=cache.frame_end, baked=cache.is_baked,
                external=cache.use_external, disk=cache.use_disk_cache)
    return meta, owners


def snapshot(owners):
    return {key: getattr(owner, key) for key, owner in owners.items()}


def adjust(meta, owners, key, value):
    need(not any(meta[k] for k in ('baked', 'external', 'disk')), 'Use an unbaked working copy with a memory cache')
    need(key in owners, 'Unsupported or disabled setting: '+key)
    owner = owners[key]
    prop = owner.bl_rna.properties[key]
    value = float(value)
    need(math.isfinite(value) and prop.hard_min <= value <= prop.hard_max and not owner.is_property_readonly(key),
         'Value is outside the editable range')
    if prop.type == 'INT':
        need(value.is_integer(), 'Expected an integer')
        value = int(value)
    if key.startswith('limit_ang_'):
        prefix = key.rsplit('_', 1)[0]
        need(value <= getattr(owner, prefix+'_upper') if key.endswith('_lower') else
             value >= getattr(owner, prefix+'_lower'), 'Inverted angular limits')
    prev = getattr(owner, key)
    setattr(owner, key, value)
    actual = getattr(owner, key)
    need(prev != actual and math.isclose(actual, value, rel_tol=1e-6, abs_tol=1e-9), 'Setting unchanged or clamped')
    return actual


def summarize(samples, profile):
    """Pure validation for DAPS. A parameter readback alone does not certify playback."""
    target, key = profile['target'], profile['parameter']
    need(all(samples[k] == profile[k] for k in ('object', 'input_sha256', 'candidate_sha256')) and
         samples['target'] == target and samples['object'] == target['object'], 'Target mismatch')
    before, after = profile['before'], samples['after']
    need(key in before and set(before) == set(after) and set(before) <= set(PARAMETERS[target['kind']]) and
         all(type(x) in (int, float) and math.isfinite(x) for x in (*before.values(), *after.values())) and
         [k for k in before if before[k] != after[k]] == [key] and profile['requested'] == after[key],
         'Expected one verified parameter change')
    return dict(status='needs_playback_review', signoff=None, issues={}, kind=target['kind'],
                part=target['part'], parameter=key, before=before[key], after=after[key],
                playback='not_measured', contacts='not_measured')


def run(argv):
    import bpy
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--kind', choices=PARAMETERS, required=True)
    p.add_argument('--object', required=True)
    p.add_argument('--part', default='')
    p.add_argument('--set', metavar='PARAMETER=VALUE')
    p.add_argument('--out', type=Path)
    a = p.parse_args(argv)
    need(bpy.app.background, 'Use a separate background Blender process')
    source = a.source.resolve(strict=True)
    need(source.is_file() and source.suffix.lower() == '.blend', 'Expected a .blend file')
    need((a.set is None) == (a.out is None), 'Pass --set and --out together')
    if a.out is not None:
        out = a.out.absolute()
        need(out.parent.resolve(strict=True) == out.parent and not out.exists() and not out.is_symlink(),
             'Choose a new directory under an existing local parent')
    original = digest(source)

    def inspect(path):
        need('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False),
             'Could not open scene')
        return resolve(bpy.context.scene, a.kind, a.object, a.part)

    target, controls = inspect(source)
    before = snapshot(controls)
    if a.set is None:
        return dict(target=target, settings=before, input_sha256=original, execution='read_only')
    key, _, value = a.set.partition('=')
    requested = adjust(target, controls, key, value)
    out.mkdir()
    candidate = out / 'candidate.blend'
    need('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(candidate), copy=True, relative_remap=True),
         'Could not save candidate')
    check, controls = inspect(candidate)
    need(digest(source) == original, 'Source changed during inspection')
    ids = dict(input_sha256=original, candidate_sha256=digest(candidate), object=a.object)
    profile = dict(ids, target=target, parameter=key, requested=requested, before=before)
    samples = dict(ids, target=check, after=snapshot(controls))
    summary = summarize(samples, profile)
    files = {'profile.json': write(out/'profile.json', profile), 'samples.json': write(out/'samples.json', samples)}
    result = dict(ids, schema='daps.physics.1', status=summary['status'], files=files, summary=summary, signoff=None)
    write(out/'report.json', result)
    return result


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[sys.argv.index('--')+1:]), ensure_ascii=False, allow_nan=False))
