"""Read-only reduction and surface comparison for a matched high and rebuilt base in Blender."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def counts():
    return dict(faces=0, triangles=0, quads=0, ngons=0, triangle_equivalent=0)


def budget(high, base, max_triangles=None):
    """Compare like-for-like totals. Combining triangles alone does not save geometry."""
    result, problems = {}, []
    for region in high:
        a, b = high[region], base[region]
        delta = {k: b[k] - a[k] for k in a}
        result[region] = dict(high=a, base=b, delta=delta)
        if not a['faces'] or not b['faces']:
            problems.append(region + ':missing_surface')
        elif region in ('total', 'exterior'):
            if delta['faces'] >= 0:
                problems.append(region + ':no_face_reduction')
            if delta['triangle_equivalent'] >= 0:
                problems.append(region + ':no_triangle_reduction')
    if max_triangles is not None and base['total']['triangle_equivalent'] > max_triangles:
        problems.append('total:over_budget')
    return result, problems


def surface(mesh, matrix, materials, inner, *, counts_only=False):
    """Use Blender's own tessellation for the distance queries, including nonplanar quads."""
    from mathutils.bvhtree import BVHTree
    if not mesh.polygons or mesh.is_editmode or matrix.to_3x3().determinant() == 0:
        raise ValueError('expected a nonempty, nonsingular object in object mode')
    layers = {'exterior': [], **{'inner/' + name: [] for name in inner}} if inner else {'total': []}
    stats = {key: counts() for key in ['total', *layers]}
    by_slot = ['inner/' + name if name in inner else 'exterior' for name in materials]

    def layer(face):
        if not inner:
            return 'total'
        return by_slot[face.material_index] if face.material_index < len(by_slot) else 'exterior'

    for face in mesh.polygons:
        row = stats[layer(face)]
        n = len(face.vertices)
        row['faces'] += 1
        row['triangles' if n == 3 else 'quads' if n == 4 else 'ngons'] += 1
        row['triangle_equivalent'] += n - 2
    if inner:
        for key in stats['total']:
            stats['total'][key] = sum(stats[k][key] for k in layers)
    if counts_only:
        return stats
    points = [matrix @ v.co for v in mesh.vertices]
    if any(not all(math.isfinite(x) for x in p) for p in points):
        raise ValueError('nonfinite world coordinates')
    mesh.calc_loop_triangles()
    for tri in mesh.loop_triangles:
        layers[layer(tri)].append(tuple(tri.vertices))
    regions = {}
    for name, tris in layers.items():
        if len(tris) != stats[name]['triangle_equivalent']:
            raise ValueError('invalid tessellation in ' + name)
        if tris:
            regions[name] = (points, tris, BVHTree.FromPolygons(points, tris, all_triangles=True))
    return stats, regions


def nearest(src, dst, sample_limit):
    """Stratify by triangle order. Test corners and centroid to expose both peaks and bridging."""
    points, tris, _ = src
    tree = dst[2]
    take = min(len(tris), sample_limit)
    values, worst = [], None
    for i in range(take):
        idx = (2*i + 1) * len(tris) // (2*take)
        a, b, c = (points[v] for v in tris[idx])
        for p in (a, b, c, (a+b+c)/3):
            hit, _, _, d = tree.find_nearest(p)
            if hit is None or not math.isfinite(d):
                raise ValueError('could not measure surface distance')
            values.append(d)
            if worst is None or d > worst['distance']:
                worst = dict(distance=d, point=list(p), nearest=list(hit))
    values.sort()
    return dict(sampled_triangles=take, available_triangles=len(tris), samples=len(values),
                p95=values[math.ceil(0.95*len(values))-1], maximum=worst)


def compare_surface(high, target, sample_limit):
    return {key: dict(from_high=nearest(high[key], target[key], sample_limit),
                      to_high=nearest(target[key], high[key], sample_limit))
            for key in high if key in target}


def footprint(mesh, matrix, face):
    return tuple(sorted(tuple(matrix @ mesh.vertices[i].co) for i in face.vertices))


def check_regions(obj, matrix, groups, base_faces):
    """Look for entire requested source regions retained exactly, independent of point indices."""
    rows = {}
    for name in groups:
        group = obj.vertex_groups.get(name)
        if group is None:
            raise ValueError('missing high reference group: ' + name)
        members = {v.index for v in obj.data.vertices
                   if any(g.group == group.index and g.weight > 0 for g in v.groups)}
        faces = retained = 0
        for f in obj.data.polygons:
            if all(i in members for i in f.vertices):
                faces += 1
                retained += footprint(obj.data, matrix, f) in base_faces
        if not faces:
            raise ValueError('no complete source faces in group: ' + name)
        rows[name] = dict(source_faces=faces, exact_corner_sets=retained)
    return rows


def preview(obj, matrix, level, inner):
    """Apply only a fresh Catmull-Clark modifier to a disposable copy of the authored cage."""
    import bpy
    mesh = obj.data.copy()
    tmp = bpy.data.objects.new('DAPS preview', mesh)
    try:
        bpy.context.scene.collection.objects.link(tmp)
        if mesh.shape_keys:
            tmp.shape_key_clear()
        for slot, source in zip(tmp.material_slots, obj.material_slots):
            slot.material = source.material
        mod = tmp.modifiers.new('Preview', 'SUBSURF')
        mod.levels = level
        evaluated = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return surface(evaluated.data, matrix, [s.name for s in evaluated.material_slots], inner)
    finally:
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.meshes.remove(mesh)


def read(path, name, inner, groups, *, evaluate=False, level=0, base_faces=None):
    import bpy
    if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False):
        raise ValueError('could not open ' + str(path))
    scene = bpy.context.scene
    matches = [o for o in scene.objects if o.name == name]
    if len(matches) != 1 or matches[0].type != 'MESH' or matches[0].mode != 'OBJECT':
        raise ValueError('expected one mesh in object mode: ' + name)
    obj = matches[0]
    current = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    matrix = current.matrix_world.copy()
    source = current if evaluate else obj
    if source.type != 'MESH' or not source.data:
        raise ValueError('expected an available mesh surface')
    info = dict(object=name, frame=scene.frame_current, unit_system=scene.unit_settings.system,
                scale_length=scene.unit_settings.scale_length, evaluated=evaluate,
                authored_faces=len(obj.data.polygons), vertices=len(source.data.vertices),
                mirror_axes=[list(m.use_axis) for m in obj.modifiers if m.show_viewport and m.type == 'MIRROR'],
                modifiers=[m.name for m in obj.modifiers if m.show_viewport])
    coverage = None
    if groups:
        if base_faces is None:
            coverage = {footprint(obj.data, matrix, f) for f in obj.data.polygons}
        else:
            coverage = check_regions(obj, matrix, groups, base_faces)
    stats, regions = surface(source.data, matrix, [s.name for s in source.material_slots], inner)
    if evaluate:
        # Changing subdivision on the reference must never create a budget saving.
        info['evaluated_counts'] = stats
        stats = surface(obj.data, matrix, [s.name for s in obj.material_slots], inner, counts_only=True)
    extra = preview(obj, matrix, level, inner) if level else None
    return info, stats, regions, extra, coverage


def compare(args):
    paths = [p.resolve(strict=True) for p in (args.high, args.base)]
    if any(p.suffix.lower() != '.blend' or not p.is_file() for p in paths):
        raise ValueError('expected saved .blend inputs')
    names = [args.object, args.base_object or args.object]
    if paths[0].samefile(paths[1]) and names[0] == names[1]:
        raise ValueError('choose distinct high and base objects or revisions')
    hashes = [digest(p) for p in paths]
    inner = args.inner_material
    lo, b, base, extra, faces = read(paths[1], names[1], inner, args.rebuild_group, level=args.preview)
    hi, a, high, _, coverage = read(paths[0], names[0], inner, args.rebuild_group,
                                     evaluate=args.evaluated_high, base_faces=faces)
    if (hi['unit_system'], hi['scale_length']) != (lo['unit_system'], lo['scale_length']):
        raise ValueError('match scene units and scale before measuring')
    if hi['mirror_axes'] != lo['mirror_axes'] or (hi['mirror_axes'] and (args.evaluated_high or args.preview)):
        raise ValueError('match mirror expansion on comparison copies before measuring')
    totals, problems = budget(a, b, args.max_triangles)
    for name, row in (coverage or {}).items():
        if row['source_faces'] == row['exact_corner_sets']:
            problems.append('group/' + name + ':all_source_faces_retained')
    if args.evaluated_high:
        for layer, row in hi['evaluated_counts'].items():
            if not row['faces']:
                problems.append(layer + ':missing_evaluated_reference')
    distances = dict(base=compare_surface(high, base, args.samples))
    if extra:
        preview_stats, preview_regions = extra
        distances['preview'] = compare_surface(high, preview_regions, args.samples)
        for layer in high.keys() - preview_regions.keys():
            problems.append(layer + ':missing_preview')
    check = 'preview' if extra else 'base'
    if args.max_distance is not None:
        for layer, pair in distances[check].items():
            for direction, row in pair.items():
                if row['maximum']['distance'] > args.max_distance:
                    problems.append(':'.join([check, layer, direction, 'distance_exceeded']))
    if hashes != [digest(p) for p in paths]:
        raise ValueError('input changed during comparison')
    return dict(schema='daps.topology.rebuild.1', scope='one_mesh_pair',
                high=dict(hi, sha256=hashes[0]), base=dict(lo, sha256=hashes[1]),
                budget=totals, rebuild_groups=coverage, max_triangles=args.max_triangles, preview_level=args.preview,
                preview_counts=preview_stats if extra else None, distance_unit='world_blender_units',
                distances=distances, max_distance=args.max_distance, distance_target=check,
                blockers=problems, status='blocked' if problems else 'needs_review',
                unverified=['coverage', 'edge_flow', 'detail_transfer', 'correspondence',
                            'dependencies', 'deformation', 'export'],
                writes_mesh=False, signoff=None)


def main():
    import bpy
    if not (bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv):
        raise ValueError('use a fresh background Blender process with auto-execution disabled')
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('high', type=Path)
    p.add_argument('base', type=Path)
    p.add_argument('--object', required=True, help='high mesh name')
    p.add_argument('--base-object', help='defaults to the high mesh name')
    p.add_argument('--inner-material', action='append', default=[], help='exact material name, repeatable')
    p.add_argument('--rebuild-group', action='append', default=[], help='high vertex group explicitly requiring new flow, repeatable')
    p.add_argument('--evaluated-high', action='store_true', help='measure against viewport geometry, keep the authored budget')
    p.add_argument('--preview', type=int, choices=(0, 1, 2), default=0)
    p.add_argument('--samples', type=int, default=50000, help='triangle sample limit per layer and direction')
    p.add_argument('--max-distance', type=float, help='world units, measured on preview if enabled')
    p.add_argument('--max-triangles', type=int, help='maximum base triangle equivalents')
    p.add_argument('--report', type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.samples <= 0 or (args.max_triangles is not None and args.max_triangles <= 0):
        p.error('expected positive sample and budget counts')
    if args.max_distance is not None and (not math.isfinite(args.max_distance) or args.max_distance < 0):
        p.error('distance must be finite and non-negative')
    if '' in args.inner_material or len(set(args.inner_material)) != len(args.inner_material):
        p.error('expected distinct nonempty inner material names')
    body = json.dumps(compare(args), ensure_ascii=False, allow_nan=False, indent=2)
    if args.report:
        with args.report.open('x', encoding='utf8') as f:
            f.write(body + '\n')
    else:
        print(body)


if __name__ == '__main__':
    main()
