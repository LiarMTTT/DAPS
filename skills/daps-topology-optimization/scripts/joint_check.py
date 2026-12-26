"""Compare joint creases across different control meshes under matching Blender poses."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import numpy as np


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    require(len(items) == len(dict(items)), 'duplicate JSON field')
    return dict(items)


def read_spec(path):
    spec = json.loads(path.read_text(encoding='utf8'), object_pairs_hook=unique)
    require(isinstance(spec, dict) and set(spec) == {'regions', 'poses'}, 'expected regions and poses')
    for table in spec.values():
        require(isinstance(table, dict) and table and all(k.strip() for k in table), 'empty table or name')
    for item in spec['regions'].values():
        require(isinstance(item, dict) and set(item) - {'exclude_materials'} in (
            {'bone', 'radius', 'groups'}, {'bone', 'radius', 'source_faces', 'candidate_faces'}), 'bad region')
        r = item['radius']
        require(isinstance(item['bone'], str) and item['bone'].strip() and
                type(r) in (float, int) and math.isfinite(r) and r > 0, 'invalid joint or radius')
        for key in set(item) - {'bone', 'radius'}:
            values = item[key]
            require(isinstance(values, list) and values and
                    all((isinstance(v, str) and v.strip()) if key in ('groups', 'exclude_materials') else
                        (type(v) is int and v >= 0) for v in values)
                    and len(set(values)) == len(values), 'invalid group list or face IDs')
    for pose in spec['poses'].values():
        require(isinstance(pose, dict) and pose and all(k.strip() for k in pose), 'missing pose controls')
        for q in pose.values():
            require(isinstance(q, list) and len(q) == 4 and
                    all(type(x) in (float, int) and math.isfinite(x) for x in q) and
                    abs(sum(x*x for x in q) - 1) < 1e-5, 'expected finite unit quaternion [w,x,y,z]')
    return spec


def digest(path):
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def norm(v):
    return np.linalg.norm(v, axis=-1)


def angle(normals, faces):
    dot = np.sum(normals[faces[:, 0]] * normals[faces[:, 1]], axis=1)
    return np.degrees(np.arccos(np.clip(dot, -1, 1)))


def region(obj, item, side, rest, adjacency, joint):
    p, normals = rest
    head, tail = joint
    axis = tail-head
    radius = item['radius']
    require(norm(axis) > 0, 'zero length bone')
    axis /= norm(axis)
    if 'groups' in item:
        groups = {obj.vertex_groups[name].index for name in item['groups']}
        mask = {v.index for v in obj.data.vertices if any(g.group in groups and g.weight > 0 for g in v.groups)}
        edges = [e for e, f in adjacency.items() if len(f) == 2 and set(e) <= mask]
    else:
        selected = set(item[side+'_faces'])
        require(max(selected) < len(normals), 'face ID out of range')
        edges = [e for e, f in adjacency.items() if len(f) == 2 and set(f) <= selected]
    if 'exclude_materials' in item:
        slots = {slot.name: i for i, slot in enumerate(obj.material_slots)}
        excluded = {slots[name] for name in item['exclude_materials']}
        edges = [e for e in edges if all(obj.data.polygons[i].material_index not in excluded for i in adjacency[e])]
    edges = np.array(edges, int).reshape(-1, 2)
    d = p[edges].mean(1) - head
    interior = norm(d) <= radius
    edges = edges[interior]
    require(len(edges) > 0, 'no shared edges in joint selection')
    bands = np.clip(np.floor((d[interior] @ axis / radius + 1) * 2.5).astype(int), 0, 4)
    faces = np.array([adjacency[tuple(e)] for e in edges], int)
    lengths = norm(p[edges[:, 1]]-p[edges[:, 0]])
    require((lengths > 0).all() and (norm(normals[faces]) > 0).all(), 'degenerate rest region')
    return edges, faces, bands, lengths, angle(normals, faces)


def measure(group, rest, posed):
    edges, faces, bins, lengths, original = group
    p, normals = posed
    require((norm(normals[faces]) > 0).all(), 'collapsed pose face, inspect geometry')
    current = angle(normals, faces)
    change = current-original
    energy = lengths*np.maximum(change, 0.)
    total = float(energy.sum())
    fractions = np.bincount(bins, weights=energy, minlength=5)/total if total > 0 else None

    def spot(i):
        return dict(edge=edges[i].tolist(), faces=faces[i].tolist(), band=int(bins[i]),
                    rest_xyz=rest[0][edges[i]].mean(0).tolist(), pose_xyz=p[edges[i]].mean(0).tolist(),
                    rest_deg=float(original[i]), pose_deg=float(current[i]), change_deg=float(change[i]))

    return dict(p95_deg=float(np.percentile(current, 95)), peak=spot(current.argmax()),
                p95_increase_deg=float(np.percentile(np.maximum(change, 0), 95)),
                largest_change=spot(change.argmax()), max_travel=float(norm(p[edges]-rest[0][edges]).max()),
                band_share=fractions.tolist() if fractions is not None else None,
                max_band_share=float(fractions.max()) if fractions is not None else None,
                rise_weighted_deg=total/float(lengths.sum()))


def read(path, name, side, spec):
    import bpy
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False),
            'failed to open input')
    ctx = bpy.context
    objects = [o for o in ctx.scene.objects if o.name == name]
    require(len(objects) == 1 and objects[0].type == 'MESH' and objects[0].mode == 'OBJECT', 'expected one mesh')
    obj = objects[0]
    mods = [m for m in obj.modifiers if m.show_viewport]
    require(len(mods) == 1 and mods[0].type == 'ARMATURE', 'expected a single active Armature modifier')
    rig = mods[0].object
    require(rig and rig.data.pose_position == 'POSE', 'missing active rig')
    bones = rig.pose.bones
    commands = sorted(set().union(*spec['poses'].values()))
    require(all(b in bones and bones[b].rotation_mode == 'QUATERNION' for b in commands),
            'missing bone or non-quaternion control')
    home = {b: bones[b].rotation_quaternion.copy() for b in commands}
    adjacency = defaultdict(list)
    for face in obj.data.polygons:
        for edge in face.edge_keys:
            adjacency[tuple(sorted(edge))].append(face.index)

    def snapshot():
        ctx.view_layer.update()
        deps = ctx.evaluated_depsgraph_get()
        current = obj.evaluated_get(deps)
        m = current.data
        require(len(m.vertices) == len(obj.data.vertices) and len(m.polygons) == len(obj.data.polygons),
                'evaluated topology mismatch')
        def world(items, prop, vector):
            data = np.empty(3*len(items), dtype=np.float32)
            items.foreach_get(prop, data)
            matrix = np.asarray(current.matrix_world, float)
            linear = matrix[:3, :3]
            a = data.reshape(-1, 3)
            result = a @ np.linalg.inv(linear) if vector else a @ linear.T + matrix[:3, 3]
            require(np.isfinite(result).all(), 'nonfinite mesh')
            return result / np.maximum(norm(result)[:, None], 1e-20) if vector else result
        actual = rig.evaluated_get(deps)
        matrices = np.asarray([actual.matrix_world @ actual.pose.bones[b].matrix for b in bone_names])
        return (world(m.vertices, 'co', False), world(m.polygons, 'normal', True)), matrices

    bone_names = sorted(set(commands) | {item['bone'] for item in spec['regions'].values()} |
                        {b.name for b in rig.data.bones if b.use_deform})
    rest, initial = snapshot()
    states = [initial]
    regions, groups = {}, {}
    for label, item in spec['regions'].items():
        joint = bones[item['bone']]
        points = np.asarray([list(rig.matrix_world @ x) for x in (joint.head, joint.tail)])
        group = groups[label] = region(obj, item, side, rest, adjacency, points)
        regions[label] = dict(edges=len(group[0]), rest_p95_deg=float(np.percentile(group[4], 95)),
                              rest_max_deg=float(group[4].max()), band_edges=np.bincount(group[2], minlength=5).tolist())
    rows = {}
    for label, pose in spec['poses'].items():
        try:
            for b, quat in pose.items():
                bones[b].rotation_quaternion = quat
            posed, matrices = snapshot()
            states.append(matrices)
            measures = {k: measure(group, rest, posed) for k, group in groups.items()}
        finally:
            for b in pose:
                bones[b].rotation_quaternion = home[b]
        reset, matrices = snapshot()
        rows[label] = dict(regions=measures, reset_max=float(norm(reset[0]-rest[0]).max()),
                           reset_bone_residual=float(np.abs(matrices-initial).max()))
    unit = ctx.scene.unit_settings
    data = dict(object=name, frame=ctx.scene.frame_current, units=[unit.system, unit.scale_length],
                regions=regions, poses=rows)
    return data, bone_names, np.array(states)

def compare(args):
    paths = [p.resolve(strict=True) for p in (args.source, args.candidate, args.poses)]
    require(all(p.is_file() for p in paths) and all(p.suffix.lower() == '.blend' for p in paths[:2])
            and paths[2].suffix.lower() == '.json', 'expected two .blend files and one JSON table')
    hashes = [digest(p) for p in paths]
    spec = read_spec(paths[2])
    a, names, x = read(paths[0], args.object, 'source', spec)
    b, others, y = read(paths[1], args.candidate_object or args.object, 'candidate', spec)
    require(a['units'] == b['units'] and a['frame'] == b['frame'], 'match units and saved frame')
    require(names == others and np.isfinite(x).all() and np.isfinite(y).all() and
            np.max(np.abs(x-y)) <= 1e-5, 'evaluated bone poses do not match')
    differences = {}
    warnings = []
    for label, pose in spec['poses'].items():
        left, right = a['poses'][label], b['poses'][label]
        for side, row in [('source', left), ('candidate', right)]:
            if row['reset_max'] > 1e-6 or row['reset_bone_residual'] > 1e-6:
                warnings.append([label, side, 'reset_drift'])
            if all(r['max_travel'] <= 1e-6 for r in row['regions'].values()):
                warnings.append([label, side, 'no_observed_motion'])
        differences[label] = delta = {}
        for key in spec['regions']:
            u, v = left['regions'][key], right['regions'][key]
            delta[key] = dict(peak_deg=v['peak']['pose_deg']-u['peak']['pose_deg'],
                              p95_deg=v['p95_deg']-u['p95_deg'],
                              largest_change_deg=v['largest_change']['change_deg']-u['largest_change']['change_deg'],
                              rise_weighted_deg=v['rise_weighted_deg']-u['rise_weighted_deg'])
    require(hashes == [digest(p) for p in paths], 'input changed during comparison')
    return dict(schema='daps.topology.joints.1', source=dict(a, sha256=hashes[0]),
                candidate=dict(b, sha256=hashes[1]), poses_sha256=hashes[2], regions=spec['regions'],
                max_bone_matrix_difference=float(np.abs(x-y).max()), candidate_minus_source=differences,
                warnings=warnings, status='needs_review', writes_mesh=False, signoff=None)


def main():
    import bpy
    flags = sys.argv[:sys.argv.index('--')]
    require(bpy.app.background and not bpy.data.filepath and '--factory-startup' in flags
            and '--disable-autoexec' in flags and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
            'expected fresh background Blender with automatic scripts disabled')
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('source', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('poses', type=Path)
    parser.add_argument('--object', required=True)
    parser.add_argument('--candidate-object')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(args.report.suffix.lower() == '.json' and not args.report.exists(), 'choose a new JSON output')
    body = json.dumps(compare(args), ensure_ascii=False, allow_nan=False, indent=2)
    with args.report.open('x', encoding='utf8') as f:
        f.write(body+'\n')


if __name__ == '__main__':
    main()
