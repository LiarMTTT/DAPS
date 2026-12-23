"""Bounded topology candidates in an isolated Blender background process."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCHEMA = 'daps.topology.1'
sys.dont_write_bytecode = True


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def ids(value, label):
    try:
        result = [int(x) for x in value.split(',')]
    except (TypeError, ValueError):
        raise ValueError(f'{label} must be comma-separated integer indices')
    require(result and len(result) == len(set(result)) and min(result) >= 0,
            f'{label} must contain unique nonnegative indices')
    return sorted(result)


def valid_indices(value, upper, label, empty=False):
    require(isinstance(value, list) and (empty or bool(value)) and
            all(type(i) is int and 0 <= i < upper for i in value) and
            value == sorted(set(value)), f'{label} needs unique sorted integer indices in range')


def protected_regions(path, source_hash, obj, locks):
    """Expand an explicitly supplied assessment brief. Never use report samples as complete selections."""
    if path is None:
        return locks, None
    raw = path.read_bytes()
    brief = json.loads(raw.decode('utf-8-sig'))
    require(isinstance(brief, dict) and brief.get('input_sha256') == source_hash,
            'planned motion zones belong to another source')
    zones = brief.get('regions')
    require(isinstance(zones, dict) and isinstance(zones.get(obj.name), list) and zones[obj.name],
            'no planned zones declared for this object')
    labels, fixed = [], set()
    for row in zones[obj.name]:
        require(isinstance(row, dict) and set(row) in ({'name','vertices'},{'name','group'})
                and isinstance(row['name'], str) and row['name'].strip() and row['name'] not in labels,
                'invalid or duplicate planned motion zone')
        labels.append(row['name'])
        if 'vertices' in row:
            points = row['vertices']
            require(isinstance(points, list) and points and
                    all(type(v) is int and 0 <= v < len(obj.data.vertices) for v in points),
                    'invalid vertices for planned motion zone')
        else:
            require(isinstance(row['group'], str) and row['group'].strip(), 'empty protected group')
            group = obj.vertex_groups.get(row['group'])
            require(group is not None, 'missing protected group')
            points = [v.index for v in obj.data.vertices if any(g.group == group.index and g.weight > 0
                                                                 for g in v.groups)]
            require(points, 'empty protected group')
        fixed.update(points)
    return sorted(fixed.union(locks)), dict(brief_sha256=hashlib.sha256(raw).hexdigest(),
                                            names=labels, vertices=len(fixed))


def mesh_snapshot(obj):
    mesh = obj.data
    return ([tuple(float(c) for c in v.co) for v in mesh.vertices],
            [tuple(p.vertices) for p in mesh.polygons],
            [tuple(e.vertices) for e in mesh.edges])


def blockers(obj, faces, locks, region):
    mesh = obj.data
    issues = []
    region_set = set(region)
    checks = [(mesh.users != 1, 'mesh datablock is shared'),
              (bool(mesh.shape_keys), 'shape keys'),
              (bool(mesh.uv_layers), 'UV layers'),
              (bool(mesh.color_attributes), 'color attributes'),
              (bool(obj.vertex_groups), 'vertex groups or weights'),
              (bool(obj.modifiers), 'modifiers or rig dependencies'),
              (bool(obj.constraints), 'object constraints'),
              (bool(obj.parent or obj.children), 'object hierarchy'),
              (bool(obj.animation_data or mesh.animation_data), 'animation data'),
              (bool(obj.library or mesh.library), 'linked data'),
              (bool(obj.material_slots), 'material assignments'),
              (any(p.use_smooth for p in mesh.polygons), 'smooth shading flags'),
              (any(e.use_seam or e.use_edge_sharp for e in mesh.edges), 'seam or sharp edge flags'),
              (any(v.hide for v in mesh.vertices) or any(e.hide for e in mesh.edges) or
               any(p.hide for p in mesh.polygons), 'hidden mesh elements'),
              (bool(getattr(mesh, 'has_custom_normals', False)), 'custom split normals'),
              (bool(mesh.attributes and any(a.name not in {'position', '.edge_verts', '.corner_vert',
                 '.corner_edge', '.select_vert', '.select_edge', '.select_poly', '.hide_vert',
                 '.hide_edge', '.hide_poly', 'material_index', 'sharp_face', 'sharp_edge'}
                 for a in mesh.attributes)), 'custom mesh attributes')]
    issues.extend(message for condition, message in checks if condition)
    for other in bpy.data.objects:
        if other == obj:
            continue
        if other.parent == obj:
            issues.append('other object depends on target')
        for constraint in other.constraints:
            for prop in constraint.bl_rna.properties:
                if prop.type == 'POINTER':
                    try:
                        if getattr(constraint, prop.identifier) == obj:
                            issues.append('other constraint depends on target')
                    except (AttributeError, TypeError):
                        pass
        for mod in other.modifiers:
            for prop in mod.bl_rna.properties:
                if prop.type == 'POINTER':
                    try:
                        if getattr(mod, prop.identifier) == obj:
                            issues.append('other modifier depends on target')
                    except (AttributeError, TypeError):
                        pass
    face_edges = set()
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            face_edges.add(tuple(sorted((a, b))))
    if any(tuple(sorted(e)) not in face_edges for e in mesh_snapshot(obj)[2]):
        issues.append('loose edges require a separate repair')
    region_vertices = set().union(*(set(faces[i]) for i in region_set))
    if region_vertices & set(locks):
        issues.append('locked vertices intersect selected region')
    return sorted(set(issues))


def ring_of(faces):
    directed = {}
    counts = {}
    for f in faces:
        if len(f) < 3 or len(f) != len(set(f)):
            return None
        for a, b in zip(f, f[1:] + f[:1]):
            edge = tuple(sorted((a, b)))
            counts[edge] = counts.get(edge, 0) + 1
            directed.setdefault(edge, []).append((a, b))
    if any(count > 2 or (count == 2 and directed[edge][0] != directed[edge][1][::-1])
           for edge, count in counts.items()):
        return None
    boundary = [directed[e][0] for e, count in counts.items() if count == 1]
    outgoing = {}
    for a, b in boundary:
        if a in outgoing:
            return None
        outgoing[a] = b
    if not boundary:
        return None
    ring = [boundary[0][0]]
    for _ in boundary:
        nxt = outgoing.get(ring[-1])
        if nxt is None:
            return None
        ring.append(nxt)
    if ring[-1] != ring[0] or len(set(ring[:-1])) != len(boundary):
        return None
    return ring[:-1]


def normal_area(face, xyz):
    origin = Vector(xyz[face[0]])
    normal = Vector((0, 0, 0))
    for i in range(1, len(face)-1):
        normal += (Vector(xyz[face[i]])-origin).cross(Vector(xyz[face[i+1]])-origin)
    return normal


def planar_convex(ring, xyz, tolerance):
    normal = normal_area(ring, xyz)
    scale = max((Vector(xyz[a])-Vector(xyz[b])).length for a in ring for b in ring)
    if normal.length <= 1e-12 or scale <= 1e-12:
        return False
    unit = normal.normalized()
    if any(abs((Vector(xyz[v])-Vector(xyz[ring[0]])).dot(unit)) > tolerance*scale for v in ring):
        return False
    crosses = []
    for i in range(len(ring)):
        a, b, c = (Vector(xyz[ring[(i+j)%len(ring)]]) for j in range(3))
        crosses.append((b-a).cross(c-b).dot(unit))
    return min(crosses) >= -1e-10*scale*scale and max(crosses) > 1e-10*scale*scale


def patch_geometry_ok(patch, ring, xyz, tolerance, center=None):
    """Check the entire patch, including its center, against the boundary plane."""
    if not planar_convex(ring, xyz, tolerance):
        return False
    normal = normal_area(ring, xyz)
    unit = normal.normalized()
    scale = max((Vector(xyz[a])-Vector(xyz[b])).length for a in ring for b in ring)
    origin = Vector(xyz[ring[0]])
    patch_vertices = {v for f in patch for v in f}
    if any(abs((Vector(xyz[v])-origin).dot(unit)) > tolerance*scale for v in patch_vertices):
        return False
    if any(normal_area(f, xyz).dot(normal) <= 1e-12 for f in patch):
        return False
    if center is not None:
        p = Vector(xyz[center])
        for a, b in zip(ring, ring[1:] + ring[:1]):
            va, vb = Vector(xyz[a]), Vector(xyz[b])
            if (vb-va).cross(p-va).dot(unit) < -tolerance*scale*scale:
                return False
    return True


def triangles(faces):
    return sum(max(len(f)-2, 0) for f in faces)


def boundaries(faces):
    counts = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            edge = tuple(sorted((a, b)))
            counts[edge] = counts.get(edge, 0) + 1
    return {edge for edge, count in counts.items() if count == 1}


def actual_triangles(mesh):
    if hasattr(mesh, 'calc_loop_triangles'):
        mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def min_angle(triangles, xyz):
    result = 180.0
    for tri in triangles:
        for i in range(3):
            a, b, c = (Vector(xyz[tri[(i+j)%3]]) for j in range(3))
            u, v = b-a, c-a
            if u.length <= 1e-12 or v.length <= 1e-12:
                return 0.0
            result = min(result, math.degrees(u.angle(v)))
    return result


def candidates(xyz, faces, edges, region, locks, tolerance, gain):
    actions = []
    used = set()
    region_set = set(region)
    lock_set = set(locks)
    edge_faces = {}
    vertex_faces = {}
    mesh_edges = {tuple(sorted(e)) for e in edges}
    for i, f in enumerate(faces):
        for v in f:
            vertex_faces.setdefault(v, []).append(i)
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(i)
    # A valence-four planar triangle fan or quad grid can lose its interior center.
    region_vertices = sorted(set().union(*(set(faces[i]) for i in region_set)))
    for center in region_vertices:
        if center in lock_set:
            continue
        incident = vertex_faces.get(center, [])
        if len(incident) != 4 or any(i not in region_set or i in used for i in incident):
            continue
        face_size = len(faces[incident[0]])
        if face_size not in (3, 4) or any(len(faces[i]) != face_size for i in incident):
            continue
        ring = ring_of([faces[i] for i in incident])
        if not ring or len(ring) != (4 if face_size == 3 else 8) or center in ring:
            continue
        patch = [faces[i] for i in incident]
        if not patch_geometry_ok(patch, ring, xyz, tolerance, center=center):
            continue
        if any(len(edge_faces.get(tuple(sorted((a, b))), [])) > 2
               for f in patch for a, b in zip(f, f[1:] + f[:1])):
            continue
        old = sum((normal_area(faces[i], xyz).length for i in incident))
        new = normal_area(ring, xyz).length
        if abs(old-new) > tolerance*max(old, 1e-12):
            continue
        action = dict(id=f'center-{center}', kind='dissolve_flat_center', faces=incident,
                      vertex=center, replacement=[ring],
                      triangle_budget_before=triangles([faces[i] for i in incident]),
                      triangle_budget_after=triangles([ring]),
                      reason='planar, convex, fully selected four-face center with no protected payload',
                      usage_limit=('static flat region only; never use eight-sided result at a joint'
                                   if face_size == 4 else 'review quad deformation before acceptance'))
        actions.append(action)
        used.update(incident)
    for edge, pair in sorted(edge_faces.items()):
        if len(pair) != 2 or any(i not in region_set or i in used or len(faces[i]) != 3 for i in pair):
            continue
        ring = ring_of([faces[i] for i in pair])
        if not ring or len(ring) != 4 or not patch_geometry_ok([faces[i] for i in pair], ring, xyz, tolerance):
            continue
        if any(len(edge_faces.get(tuple(sorted((a, b))), [])) > 2
               for i in pair for a, b in zip(faces[i], faces[i][1:] + faces[i][:1])):
            continue
        if set(ring[::2]) == set(edge):
            replacement = [[ring[1], ring[2], ring[3]], [ring[1], ring[3], ring[0]]]
            new_edge = tuple(sorted((ring[1], ring[3])))
        elif {ring[1], ring[3]} == set(edge):
            replacement = [ring[:3], [ring[0], ring[2], ring[3]]]
            new_edge = tuple(sorted((ring[0], ring[2])))
        else:
            continue
        if new_edge in edge_faces or new_edge in mesh_edges:
            continue
        before = min_angle([faces[i] for i in pair], xyz)
        after = min_angle(replacement, xyz)
        if after >= before + gain:
            action = dict(id=f'flip-{edge[0]}-{edge[1]}', kind='rotate_triangle_diagonal',
                          faces=pair, edge=list(edge), replacement=replacement,
                          min_angle_before_deg=round(before, 5), min_angle_after_deg=round(after, 5),
                          triangle_budget_before=2, triangle_budget_after=2,
                          reason='convex planar pair with improved worst triangle angle; triangle count unchanged')
        else:
            action = dict(id=f'merge-{edge[0]}-{edge[1]}', kind='merge_planar_triangles',
                          faces=pair, edge=list(edge), replacement=[ring],
                          triangle_budget_before=2, triangle_budget_after=2,
                          reason='convex planar pair; diagonal removed, evaluated triangle count unchanged')
        actions.append(action)
        used.update(pair)
    return actions


def build_candidate(obj, actions):
    xyz, faces, _ = mesh_snapshot(obj)
    by_first = {min(a['faces']): a for a in actions}
    removed = set(i for a in actions for i in a['faces'])
    vertices_to_drop = {a['vertex'] for a in actions if a['kind'] == 'dissolve_flat_center'}
    result_faces = []
    for i, face in enumerate(faces):
        if i in by_first:
            result_faces.extend(tuple(f) for f in by_first[i]['replacement'])
        elif i not in removed:
            result_faces.append(face)
    keep = [i for i in range(len(xyz)) if i not in vertices_to_drop]
    remap = {old: new for new, old in enumerate(keep)}
    mesh = bpy.data.meshes.new(obj.data.name + '_topology_candidate')
    mesh.from_pydata([xyz[i] for i in keep], [], [[remap[v] for v in f] for f in result_faces])
    mesh.update(calc_edges=True)
    return mesh, dict(changed_faces=sorted(removed), dropped_vertices=sorted(vertices_to_drop),
                      source_vertex_for_candidate=keep, candidate_faces=len(result_faces),
                      source_faces=len(faces), candidate_vertices=len(keep), source_vertices=len(xyz),
                      triangle_budget_before=triangles(faces), triangle_budget_after=triangles(result_faces),
                      candidate_faces_expected=[[remap[v] for v in f] for f in result_faces],
                      unaffected_faces_before=[list(f) for i, f in enumerate(faces) if i not in removed],
                      downstream_recheck=['shape keys if created later', 'UV layout and texture alignment',
                                          'vertex weights and rig deformation', 'normals and shading',
                                          'export and application runtime'])


def open_object(source, name):
    require(source.suffix.lower() == '.blend', 'source must be a saved .blend')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    matches = [o for o in bpy.context.scene.objects if o.type == 'MESH' and (not name or o.name == name)]
    require(len(matches) == 1, 'select exactly one mesh with --object')
    return matches[0]


def report(args, source_hash, obj_name, status, **extra):
    files = {str(p.relative_to(args.out)).replace('\\', '/'): digest(p)
             for p in sorted(args.out.rglob('*')) if p.is_file() and p.name != 'report.json'}
    return dict(schema=SCHEMA, operation=args.command, object=obj_name,
                input_sha256=source_hash, files=files, status=status, signoff=None, **extra)


def run(args):
    require(bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv, 'isolated factory background Blender required')
    args.source = args.source.resolve(strict=True)
    args.out = args.out.resolve()
    require(not args.out.exists(), 'output directory already exists')
    require(args.source != args.out and args.source not in args.out.parents,
            'output may not contain source')
    args.out.mkdir(parents=True)
    source_hash = digest(args.source)
    obj_name = args.object if args.command == 'plan' else None
    try:
        if args.command == 'trial':
            reviewed = json.loads(args.plan.read_text(encoding='utf-8-sig'))
            require(reviewed.get('schema') == SCHEMA and reviewed.get('operation') == 'plan', 'wrong plan schema')
            require(reviewed.get('input_sha256') == source_hash, 'stale source hash')
            require(reviewed.get('reviewed') is True, 'plan needs explicit reviewed:true')
            obj_name = reviewed['object']
        obj = open_object(args.source, obj_name)
        obj_name = obj.name
        xyz, faces, edges = mesh_snapshot(obj)
        if args.command == 'plan':
            region = ids(args.faces, '--faces')
            locks = ids(args.lock_vertices, '--lock-vertices') if args.lock_vertices else []
            tolerance, gain = args.flat_tolerance, args.min_gain_deg
        else:
            region, locks = reviewed['region_faces'], reviewed['locked_vertices']
            tolerance, gain = reviewed['flat_tolerance'], reviewed['min_gain_deg']
        valid_indices(region, len(faces), 'region_faces')
        valid_indices(locks, len(xyz), 'locked_vertices', empty=True)
        require(type(tolerance) in (int, float) and type(gain) in (int, float) and
                math.isfinite(tolerance) and math.isfinite(gain) and
                0 < tolerance <= 0.01 and 0 <= gain <= 45, 'invalid tolerance or angle gain')
        source_actual_triangles = actual_triangles(obj.data)
        require(source_actual_triangles == triangles(faces), 'source actual loop triangles differ from face budget')
        locks, protected = protected_regions(args.protect_brief, source_hash, obj, locks)
        blocked = blockers(obj, faces, locks, region)
        actions = [] if blocked else candidates(xyz, faces, edges, region, locks, tolerance, gain)
        plan = dict(schema=SCHEMA, operation='plan', input_sha256=source_hash, object=obj.name,
                    region_faces=region, locked_vertices=locks, protected_regions=protected,
                    flat_tolerance=tolerance,
                    min_gain_deg=gain, actions=actions, blocked=blocked,
                    triangle_budget_before=triangles(faces),
                    triangle_budget_if_all_actions=triangles(faces) + sum(a['triangle_budget_after']-a['triangle_budget_before'] for a in actions))
        if args.command == 'plan':
            write(args.out/'plan.json', plan)
            status = 'blocked' if blocked else ('needs_review' if actions else 'no_safe_candidate')
            result = report(args, source_hash, obj_name, status, region_faces=region,
                            candidate_actions=len(actions), blocked=blocked,
                            reason=('; '.join(blocked) if blocked else
                                    ('review action IDs before trial' if actions else 'no bounded planar candidate in selected faces')),
                            triangle_budget_before=plan['triangle_budget_before'],
                            triangle_budget_if_all_actions=plan['triangle_budget_if_all_actions'],
                            actual_loop_triangles_before=source_actual_triangles)
        else:
            for key, value in plan.items():
                require(reviewed.get(key) == value, f'reviewed plan mismatch: {key}')
            approved = reviewed.get('approved_action_ids')
            require(isinstance(approved, list) and approved and len(approved) == len(set(approved)),
                    'approved_action_ids must be a nonempty unique list')
            chosen = [a for a in actions if a['id'] in approved]
            require(len(chosen) == len(approved), 'unknown or blocked action ID')
            require(not blocked, 'bound mesh requires manual topology and data migration')
            require(sum(len(a['faces']) for a in chosen) == len({i for a in chosen for i in a['faces']}),
                    'overlapping action regions')
            mesh, changes = build_candidate(obj, chosen)
            old_mesh = obj.data
            old_mesh_name = old_mesh.name
            obj.data = mesh
            path = args.out/'candidate.blend'
            bpy.context.preferences.filepaths.save_version = 0
            bpy.context.preferences.filepaths.file_preview_type = 'NONE'
            bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=True,
                                        check_existing=False)
            reopened = open_object(path, obj_name)
            check_xyz, check_faces, _ = mesh_snapshot(reopened)
            expected_faces = [tuple(f) for f in changes.pop('candidate_faces_expected')]
            require(check_faces == expected_faces, 'reopened face loops or winding differ')
            require(len(check_xyz) == changes['candidate_vertices'] and
                    len(check_faces) == changes['candidate_faces'], 'reopen topology differs')
            require(triangles(check_faces) == changes['triangle_budget_after'], 'reopen triangle budget differs')
            reopened_actual_triangles = actual_triangles(reopened.data)
            require(reopened_actual_triangles == changes['triangle_budget_after'],
                    'reopened actual loop triangles differ')
            keep = changes['source_vertex_for_candidate']
            require(all(tuple(check_xyz[i]) == tuple(xyz[source_i]) for i, source_i in enumerate(keep)),
                    'reopen vertex position differs')
            unaffected = {tuple(f) for f in changes.pop('unaffected_faces_before')}
            actual = {tuple(keep[v] for v in f) for f in check_faces}
            require(unaffected <= actual, 'non-target face connectivity changed')
            require(boundaries(faces) == {tuple(sorted((keep[a], keep[b]))) for a, b in boundaries(check_faces)},
                    'mesh boundary changed')
            require(digest(args.source) == source_hash, 'source changed during trial')
            changes.update(action_ids=approved, plan_sha256=digest(args.plan),
                           candidate_sha256=digest(path), region_faces=region,
                           source_mesh=old_mesh_name, reopened_object=reopened.name, protected_regions=protected)
            write(args.out/'changes.json', changes)
            result = report(args, source_hash, obj_name, 'candidate_ready',
                            changed_faces=changes['changed_faces'], dropped_vertices=changes['dropped_vertices'],
                            downstream_recheck=changes['downstream_recheck'],
                            triangle_budget_before=changes['triangle_budget_before'],
                            triangle_budget_after=changes['triangle_budget_after'],
                            source_faces=changes['source_faces'], candidate_faces=changes['candidate_faces'],
                            source_vertices=changes['source_vertices'], candidate_vertices=changes['candidate_vertices'],
                            actual_loop_triangles_before=source_actual_triangles,
                            actual_loop_triangles_after=reopened_actual_triangles,
                            non_target_connectivity='verified_after_reopen',
                            boundary_and_winding='verified_after_reopen')
        require(digest(args.source) == source_hash, 'source changed during operation')
        write(args.out/'report.json', result)
        print('DAPS TOPOLOGY', args.command, result['status'], obj_name, flush=True)
    except Exception as exc:
        write(args.out/'report.json', report(args, source_hash, obj_name, 'failed', reason=str(exc)))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    plan = commands.add_parser('plan')
    plan.add_argument('source', type=Path)
    plan.add_argument('out', type=Path)
    plan.add_argument('--object', required=True)
    plan.add_argument('--faces', required=True)
    plan.add_argument('--lock-vertices', default='')
    plan.add_argument('--flat-tolerance', type=float, default=1e-5)
    plan.add_argument('--min-gain-deg', type=float, default=5.0)
    trial = commands.add_parser('trial')
    trial.add_argument('source', type=Path)
    trial.add_argument('out', type=Path)
    trial.add_argument('--plan', type=Path, required=True)
    for command in (plan, trial):
        command.add_argument('--protect-brief', type=Path,
                             help='Lock all planned zones for this object in a version-matched assessment brief')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(args)


if __name__ == '__main__':
    main()
