"""Read-only, topology-aware mesh intake for DAPS model assessment.

All coordinates are in object space. Flags are review prompts, never pass/fail.
No operators, mode switches, shape-key value changes, or datablock writes.
"""
from collections import defaultdict, deque
from math import isfinite

import numpy as np


def _coords(items):
    a = np.empty(len(items) * 3, dtype=np.float64)
    items.foreach_get('co', a)
    return a.reshape((-1, 3))


def _safe_float(value):
    value = float(value)
    return value if isfinite(value) else None


def _triangles(mesh):
    mesh.calc_loop_triangles()
    a = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', a)
    return a.reshape((-1, 3))


def _areas(xyz, tri):
    if not len(tri):
        return np.empty(0, dtype=np.float64)
    p = xyz[tri]
    return .5 * np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1)


def _components(indices, neighbors):
    remaining = set(map(int, indices))
    result = []
    while remaining:
        seed = remaining.pop()
        component = {seed}
        queue = deque([seed])
        while queue:
            for v in neighbors[queue.popleft()]:
                if v in remaining:
                    remaining.remove(v)
                    component.add(v)
                    queue.append(v)
        result.append(component)
    return sorted(result, key=lambda s: (-len(s), min(s)))


def _group_weights(obj, group_name, count):
    group = obj.vertex_groups.get(group_name)
    if group is None:
        return None
    weights = np.zeros(count, dtype=np.float64)
    group_id = group.index
    for vertex in obj.data.vertices:
        for assignment in vertex.groups:
            if assignment.group == group_id:
                weights[vertex.index] = assignment.weight
                break
    return weights


def inspect_mesh(obj, regions=None):
    """Return a JSON-serializable assessment; input is a Blender mesh object.

    regions: [{name, vertices:[ids]} or {name, group:'vertex group name'}].
    An empty list means no requested future-action regions.
    """
    if obj is None or obj.type != 'MESH' or obj.data.is_editmode:
        raise ValueError('Object-mode mesh required')
    if regions is None:
        regions = []
    if not isinstance(regions, (list, tuple)):
        raise ValueError('regions must be a list')
    mesh = obj.data
    xyz = _coords(mesh.vertices)
    tri = _triangles(mesh)
    edge_verts = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get('vertices', edge_verts)
    polygon_ids = np.empty(len(mesh.loop_triangles), dtype=np.int32)
    mesh.loop_triangles.foreach_get('polygon_index', polygon_ids)
    native_triangles = {poly.index for poly in mesh.polygons if len(poly.vertices)==3}
    evaluated = None
    warnings = []
    evaluated_mesh = None
    try:
        depsgraph = __import__('bpy').context.evaluated_depsgraph_get()
        evaluated_obj = obj.evaluated_get(depsgraph)
        evaluated_mesh = evaluated_obj.to_mesh()
        if evaluated_mesh is not None:
            ev_xyz = _coords(evaluated_mesh.vertices)
            ev_tri = _triangles(evaluated_mesh)
            ev_area = _areas(ev_xyz, ev_tri)
            evaluated = dict(vertices=len(ev_xyz), edges=len(evaluated_mesh.edges),
                             faces=len(evaluated_mesh.polygons), triangles=len(ev_tri),
                             area=_safe_float(ev_area.sum()))
            if not len(ev_tri) or not np.isfinite(ev_xyz).all() or not evaluated['area']:
                warnings.append('evaluated_surface_empty_or_invalid')
    except Exception as exc:
        warnings.append('evaluated_mesh_unavailable: ' + str(exc))
    finally:
        if evaluated_mesh is not None:
            evaluated_obj.to_mesh_clear()

    protection = []
    keys = mesh.shape_keys
    if keys and len(keys.key_blocks):
        protection.append('shape_keys')
    if obj.modifiers:
        protection.append('modifiers')
    if keys and keys.animation_data:
        protection.append('shape_key_animation')
    if obj.vertex_groups:
        protection.append('vertex_groups')
    if mesh.uv_layers:
        protection.append('uv_layers')
    if mesh.color_attributes:
        protection.append('color_attributes')

    def key_pairs():
        if not keys:
            return
        blocks = list(keys.key_blocks)
        for index, key in enumerate(blocks[1:], 1):
            parent = key.relative_key if keys.use_relative else blocks[index-1]
            if parent == key:
                parent = blocks[0]
            limits = (key.slider_min, key.slider_max) if keys.use_relative else None
            yield (index, key.name, parent.name, key.vertex_group, _coords(parent.data), _coords(key.data), limits)

    return inspect_arrays(obj.name, xyz, edge_verts.reshape(-1, 2), tri, polygon_ids, len(mesh.polygons),
                          native_triangles, regions=regions, group=lambda k: _group_weights(obj, k, len(xyz)),
                          key_pairs=key_pairs(), protection=protection, modifiers=[m.type for m in obj.modifiers],
                          evaluated=evaluated, warnings=warnings)


def inspect_arrays(name, xyz, edges, tri, polygon_ids, face_count, native_triangles, *,
                   regions=(), group=None, key_pairs=(), protection=(), modifiers=(),
                   evaluated=None, warnings=()):
    """Object-local geometry shared by native and Blender inputs. Triangles keep original polygon indices."""
    xyz, tri, edges, polygon_ids = map(np.asarray, (xyz, tri, edges, polygon_ids))
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all():
        raise ValueError('Invalid coordinates')
    n = len(xyz)
    for items, width in ((tri, 3), (edges, 2)):
        if (items.ndim != 2 or items.shape[1] != width or items.dtype.kind not in 'iu'
                or (len(items) and (items.min() < 0 or items.max() >= n))):
            raise ValueError('Invalid geometry indices')
    if (polygon_ids.shape != (len(tri),) or polygon_ids.dtype.kind not in 'iu'
            or (len(tri) and (polygon_ids.min() < 0 or polygon_ids.max() >= face_count))):
        raise ValueError('Invalid triangle-to-polygon mapping')
    warnings = list(warnings)
    area = _areas(xyz, tri)
    total_area = float(area.sum())
    scale = max(float(np.linalg.norm(np.ptp(xyz, axis=0))) if n else 0., 1e-12)
    neighbors = [set() for _ in range(n)]
    for a, b in edges:
        neighbors[int(a)].add(int(b))
        neighbors[int(b)].add(int(a))
    original_triangles = len(native_triangles)
    vertex_tri = [[] for _ in range(n)]
    for ti, t in enumerate(tri):
        for v in t:
            vertex_tri[int(v)].append(ti)
    base = dict(vertices=n, edges=len(edges), faces=face_count,
                triangles=len(tri), area=_safe_float(total_area),
                original_triangle_faces=original_triangles,
                original_triangle_face_fraction=original_triangles/face_count if face_count else 0.,
                bounds=[xyz.min(0).tolist(), xyz.max(0).tolist()] if n else None)

    output_regions = []
    vertex_union = set()
    tri_union = set()
    hotspots_at = defaultdict(list)
    def add_region(name, source, vertices, flags=(), **extra):
        ids = set(map(int, vertices))
        # Only visit incident triangles; cost follows region size rather than
        # total mesh size for every tiny key island or isolated pole.
        candidates = {ti for v in ids for ti in vertex_tri[v]}
        tids = np.asarray(sorted(ti for ti in candidates
                                 if sum(int(v) in ids for v in tri[ti]) >= 2), dtype=np.int32)
        vertex_union.update(ids)
        tri_union.update(map(int, tids))
        region_area = float(area[tids].sum()) if len(tids) else 0.
        outside_count = len(tri) - len(tids)
        outside_area = total_area - region_area
        density = ((len(tids)/region_area)/(outside_count/outside_area)
                   if region_area > 0 and outside_area > 0 and outside_count else None)
        points = xyz[sorted(ids)] if ids else None
        record = dict(name=str(name), source=source, vertices=len(ids),
                      triangles=len(tids), triangle_fraction=len(tids)/len(tri) if len(tri) else 0.,
                      density_ratio=_safe_float(density) if density is not None else None,
                      area=_safe_float(region_area), flags=sorted(set(flags)),
                      vertex_sample=sorted(ids)[:24], triangle_sample=list(map(int, tids[:24])),
                      polygon_sample=sorted(set(map(int, polygon_ids[tids])))[:24],
                      bounds=[points.min(0).tolist(), points.max(0).tolist()] if ids else None)
        record.update(extra)
        # An isolated moving point has no two-vertex interior but still
        # influences its entire one-ring. Preserve face IDs for diagnosis.
        incident_faces = {int(polygon_ids[i]) for i in candidates}
        record['incident_polygon_sample'] = sorted(incident_faces)[:24]
        record['incident_faces'] = len(incident_faces)
        record['incident_native_triangles'] = len(incident_faces & native_triangles)
        if source == 'hotspot':
            for i in ids:
                hotspots_at[i].append(len(output_regions))
        elif hotspots_at:
            # Match actual vertex sets. No part names, distances or proximity
            # to a bounding box are used to associate a key with a hotspot.
            counts = defaultdict(int)
            for i in ids:
                for idx in hotspots_at.get(i, ()):
                    counts[idx] += 1
            if counts:
                record['intersections'] = []
                for idx, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
                    hot = output_regions[idx]
                    record['intersections'].append(dict(hotspot=hot['name'], shared_vertices=count,
                                                        flags=hot['flags']))
                    hot.setdefault('motion_regions', []).append(dict(source=source, name=name, shared_vertices=count))
        output_regions.append(record)

    # Small triangles are candidates only when a connected patch has a clear
    # boundary contrast. Global scale is a seed, not an unconditional verdict.
    hotspots = []
    positive = area[area > scale*scale*1e-12]
    if len(positive) >= 16:
        median_area = float(np.median(positive))
        tiny = set(map(int, np.flatnonzero((area < median_area*.25) & (area > scale*scale*1e-12))))
        face_neighbors = defaultdict(set)
        edge_faces = defaultdict(list)
        for ti, t in enumerate(tri):
            for a, b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])):
                edge_faces[tuple(sorted((int(a),int(b))))].append(ti)
        for linked in edge_faces.values():
            if len(linked) == 2:
                a,b = linked
                face_neighbors[a].add(b)
                face_neighbors[b].add(a)
                if min(area[a],area[b]) > scale*scale*1e-12 and max(area[a],area[b])/min(area[a],area[b]) >= 4:
                    tiny.add(a if area[a]<area[b] else b)
        while tiny:
            seed = tiny.pop()
            part = {seed}
            queue = deque([seed])
            while queue:
                for other in face_neighbors[queue.popleft()]:
                    if other in tiny:
                        tiny.remove(other)
                        part.add(other)
                        queue.append(other)
            boundary = {j for i in part for j in face_neighbors[i] if j not in part}
            if len(part) >= 4 and boundary:
                ratio = float(np.median(area[list(boundary)]) / max(np.median(area[list(part)]),1e-30))
                if ratio >= 3:
                    ids = set(map(int, tri[list(part)].ravel()))
                    hotspots.append((ids, ratio, min(part)))
        for i,(ids,ratio,anchor) in enumerate(sorted(hotspots,key=lambda x:-len(x[0]))):
            add_region('density_hotspot_' + str(i+1), 'hotspot', ids,
                       ['local_density_transition'], boundary_area_ratio=ratio,
                       triangle_anchor=int(anchor))

    # Very thin triangles and irregular valence are locatable summaries, not
    # topology errors. Keep one aggregate per connected vertex patch.
    if len(tri):
        p = xyz[tri]
        edge2 = [np.sum((p[:,i]-p[:,j])**2,axis=1) for i,j in ((0,1),(1,2),(2,0))]
        aspect = np.maximum.reduce(edge2) / np.maximum(2*area, scale*scale*1e-18)
        sliver_ids = set(map(int, tri[np.flatnonzero(aspect > 100)].ravel()))
        for i,part in enumerate(s for s in _components(sliver_ids,neighbors) if len(s)>=3):
            add_region('slender_triangles_' + str(i+1), 'hotspot', part,
                       ['slender_triangles'])
    degree = np.asarray([len(x) for x in neighbors])
    pole_ids = set(map(int,np.flatnonzero(degree >= 7)))
    flow_ids = set(map(int, np.flatnonzero([
        bool(neighbors[i]) and (degree[i] >= 6 and degree[i] >= 1.6*np.median(degree[list(neighbors[i])]))
        for i in range(n)])))
    if pole_ids or flow_ids:
        for i,part in enumerate(_components(pole_ids | flow_ids, neighbors)):
            add_region('high_valence_' + str(i+1), 'hotspot', part,
                       (['high_valence_review'] if part & pole_ids else []) +
                       (['edge_flow_discontinuity'] if part & flow_ids else []),
                       maximum_valence=int(max(degree[list(part)])))

    hotspot_count = len(output_regions)

    for spec in regions:
        if not isinstance(spec, dict) or not isinstance(spec.get('name'), str):
            raise ValueError('Each region needs a string name')
        if ('vertices' in spec) == ('group' in spec):
            raise ValueError('Region needs exactly one of vertices or group')
        if 'vertices' in spec:
            if any(type(v) is not int or v < 0 or v >= n for v in spec['vertices']):
                raise ValueError('Invalid region vertex index')
            ids = set(spec['vertices'])
            add_region(spec['name'], 'future_action', ids)
        else:
            weights = group(spec['group']) if group else None
            if weights is None:
                raise ValueError('Unknown vertex group: ' + str(spec['group']))
            add_region(spec['name'], 'future_action', np.flatnonzero(weights > 0),
                       group=spec['group'])

    key_report = []
    key_union = set()
    for index, key_name, parent_name, vertex_group, a, b, limits in key_pairs:
        if (a.shape != xyz.shape or b.shape != xyz.shape):
            raise ValueError('Shape coordinates must match the mesh')
        delta = b-a
        weights = None
        if vertex_group:
            weights = group(vertex_group) if group else None
            if weights is None:
                warnings.append('missing_key_vertex_group: ' + key_name)
        if weights is not None:
            delta *= weights[:, None]
        magnitudes = np.linalg.norm(delta, axis=1)
        threshold = max(scale * 1e-7, float(magnitudes.max(initial=0)) * 1e-3)
        affected = set(map(int, np.flatnonzero(magnitudes > threshold)))
        key_union.update(affected)
        if not np.isfinite(delta).all():
            raise ValueError("Non-finite key displacement: " + key_name)
        quality = None
        collapse_ids, flip_ids = set(), set()
        if len(tri) and affected:
            # Test only incident triangles, including hinges where just one
            # point moves. A stable endpoint can hide a folded midpoint.
            touched = np.asarray(sorted({t for v in affected for t in vertex_tri[v]}), dtype=np.int32)
            corners = tri[touched]
            p = a[corners]
            offsets = delta[corners]
            normal = np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0])
            original = np.linalg.norm(normal, axis=1)
            valid = original > 2*scale*scale*1e-12
            samples = []
            factors = {.5, 1.}
            if limits is not None:
                factors = {limits[0], limits[1]}
                for limit in (limits[0], limits[1]):
                    factors.add(.5*limit)
                factors.update(v for v in (.5, 1.) if limits[0] <= v <= limits[1])
                factors = {v for v in factors if limits[0] <= v <= limits[1] and v != 0.}
            for factor in sorted(factors):
                q = p + factor*offsets
                after = np.cross(q[:,1]-q[:,0], q[:,2]-q[:,0])
                collapse = touched[valid & (np.linalg.norm(after, axis=1) < original*.1)]
                flips = touched[valid & (np.einsum('ij,ij->i',normal,after) < 0)]
                collapse_ids.update(map(int, collapse))
                flip_ids.update(map(int, flips))
                samples.append(dict(factor=float(factor), collapse_candidates=len(collapse),
                                    normal_flip_candidates=len(flips),
                                    polygon_sample=sorted(set(map(int,polygon_ids[np.union1d(collapse,flips)])))[:24]))
            quality = dict(collapse_candidates=len(collapse_ids), normal_flip_candidates=len(flip_ids),
                           tested_triangles=int(np.count_nonzero(valid)), samples=samples)
        parts = _components(affected, neighbors)
        for part_index, part in enumerate(parts):
            incident = {ti for v in part for ti in vertex_tri[v]}
            danger = (incident & collapse_ids) | (incident & flip_ids)
            flags = []
            if not incident.isdisjoint(collapse_ids):
                flags.append('key_triangle_collapse_candidate')
            if not incident.isdisjoint(flip_ids):
                flags.append('key_normal_flip_candidate')
            add_region(key_name + ('#' + str(part_index+1) if len(parts)>1 else ''),
                       'shape_key', part, flags, key=key_name, key_index=index,
                       parent_key=parent_name, vertex_group=vertex_group or None,
                       incident_triangles=len(incident),
                       suspect_polygon_sample=sorted({int(polygon_ids[i]) for i in danger})[:24])
        key_report.append(dict(name=key_name, index=index, parent=parent_name,
                               vertex_group=vertex_group or None, affected_vertices=len(affected),
                               components=len(parts), threshold=threshold, quality=quality,
                               empty=not bool(affected)))

    # Preserve planned-region then key then geometry ordering on output.
    output_regions = output_regions[hotspot_count:] + output_regions[:hotspot_count]
    return dict(schema='daps.assessment.geometry.1', object=name, base=base,
                evaluated=evaluated, regions=output_regions, shape_keys=key_report,
                protection=list(protection), modifiers=list(modifiers),
                coverage=dict(vertices=len(vertex_union), vertex_fraction=len(vertex_union)/n if n else 0.,
                              triangles=len(tri_union), triangle_fraction=len(tri_union)/len(tri) if len(tri) else 0.,
                              shape_key_vertices=len(key_union),
                              shape_key_vertex_fraction=len(key_union)/n if n else 0.),
                warnings=warnings,
                limits=['Density, aspect and valence flags require visual review.',
                        'Key quality tests isolated key-parent geometry and group mask, not combined animation.',
                        'Evaluated counts reflect the current dependency-graph state only.'])
