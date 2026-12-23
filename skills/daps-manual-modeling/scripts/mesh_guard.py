"""Small, read-only mesh checks for one manual modeling step.

Works with Blender Mesh/object data and simple in-memory fixtures. Indices are
only local to a snapshot. Cross-snapshot matching uses unique spatial anchors;
for moved vertices pass an explicit vertex_map recorded for that edit step.
These checks do not judge silhouette, shading, deformation, or artistic signoff.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import dist, floor, isfinite


@dataclass(frozen=True)
class Snapshot:
    vertices: tuple
    edges: frozenset
    faces: tuple
    selected: frozenset


@dataclass(frozen=True)
class Report:
    ok: bool
    issues: tuple
    stats: dict


def snapshot_mesh(obj_or_mesh):
    """Capture mesh.vertices/.edges/.polygons (or .faces) without bpy imports."""
    mesh = getattr(obj_or_mesh, "data", obj_or_mesh)
    vertices = tuple(tuple(float(x) for x in v.co) for v in mesh.vertices)
    if any(len(co) != 3 or not all(isfinite(x) for x in co) for co in vertices):
        raise ValueError("vertex coordinates must be finite 3D values")
    edges = frozenset(_edge(e.vertices, len(vertices)) for e in mesh.edges)
    polygons = getattr(mesh, "polygons", None)
    if polygons is None:
        polygons = mesh.faces
    faces = tuple(tuple(int(i) for i in f.vertices) for f in polygons)
    for face in faces:
        if len(face) < 3 or len(set(face)) != len(face):
            raise ValueError("face must have at least three distinct vertices")
        if any(i < 0 or i >= len(vertices) for i in face):
            raise ValueError("face refers to a missing vertex")
        if any(_edge((a, b), len(vertices)) not in edges
               for a, b in zip(face, face[1:] + face[:1])):
            raise ValueError("face edge is missing from mesh.edges")
    selected = frozenset(i for i, v in enumerate(mesh.vertices)
                         if bool(getattr(v, "select", False)))
    return Snapshot(vertices, edges, faces, selected)


def _edge(pair, count):
    a, b = (int(i) for i in pair)
    if a == b or min(a, b) < 0 or max(a, b) >= count:
        raise ValueError("edge has invalid endpoints")
    return frozenset((a, b))


def edge_face_counts(snap):
    """Face incidences for each actual mesh edge; 0 means a wire edge."""
    counts = Counter({edge: 0 for edge in snap.edges})
    for face in snap.faces:
        for a, b in zip(face, face[1:] + face[:1]):
            counts[frozenset((a, b))] += 1
    return counts


def boundary_loops(snap):
    """Return closed face-boundary loops; raise on branches or open chains."""
    counts = edge_face_counts(snap)
    boundary = {e for e, n in counts.items() if n == 1}
    neighbors = defaultdict(set)
    for edge in boundary:
        a, b = tuple(edge)
        neighbors[a].add(b)
        neighbors[b].add(a)
    if any(len(adj) != 2 for adj in neighbors.values()):
        raise ValueError("face boundary is branched or open")
    loops = []
    remaining = set(boundary)
    while remaining:
        start = min(min(e) for e in remaining)
        loop = [start]
        previous = None
        current = start
        while True:
            options = neighbors[current] - ({previous} if previous is not None else set())
            nxt = min(options)
            edge = frozenset((current, nxt))
            if edge not in remaining:
                raise ValueError("face boundary is not a simple loop")
            remaining.remove(edge)
            if nxt == start:
                break
            if nxt in loop:
                raise ValueError("face boundary crosses itself")
            loop.append(nxt)
            previous, current = current, nxt
        loops.append(tuple(loop))
    return tuple(loops)


def _anchor(snap, point, tolerance):
    point = tuple(float(x) for x in point)
    if len(point) != 3:
        raise ValueError("anchor must be 3D")
    matches = [i for i, co in enumerate(snap.vertices) if dist(co, point) <= tolerance]
    if len(matches) != 1:
        raise ValueError("anchor matches %d vertices: %r" % (len(matches), point))
    return matches[0]


def _within(point, bounds, tolerance):
    return all(low - tolerance <= value <= high + tolerance
               for value, (low, high) in zip(point, bounds))


def _face_key(face):
    """Ignore starting corner, but preserve winding and vertex adjacency."""
    face = tuple(face)
    return min(face[i:] + face[:i] for i in range(len(face)))


def _coordinate_map(before, after, tolerance, issues):
    """Match unique positions with bounded-neighborhood spatial hashing."""
    buckets = defaultdict(dict)
    for j, co in enumerate(after.vertices):
        cell = co if tolerance == 0 else tuple(floor(x / tolerance) for x in co)
        # Repeated coincident positions occupy one entry. Count only to two:
        # no individual index is needed once correspondence is ambiguous.
        representative, count = buckets[cell].get(co, (j, 0))
        buckets[cell][co] = (representative, min(count + 1, 2))
    mapping = {}
    used = set()
    for i, co in enumerate(before.vertices):
        cell = co if tolerance == 0 else tuple(floor(x / tolerance) for x in co)
        cells = (cell,) if tolerance == 0 else (
            (cell[0] + dx, cell[1] + dy, cell[2] + dz)
            for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
        )
        candidates = []
        for neighboring in cells:
            for other, (j, count) in buckets.get(neighboring, {}).items():
                if dist(co, other) <= tolerance:
                    candidates.extend((j,) * count)
                    if len(candidates) > 1:
                        break
            if len(candidates) > 1:
                break
        if len(candidates) == 1 and candidates[0] not in used:
            mapping[i] = candidates[0]
            used.add(candidates[0])
        elif len(candidates) > 1 or (len(candidates) == 1 and candidates[0] in used):
            if "ambiguous_correspondence" not in issues:
                issues.append("ambiguous_correspondence")
    return mapping


def check_step(before, after, *, allowed_bbox=None, max_motion=None,
               vertex_map=None, expected_selected=None, expected_pairs=(),
               expected_boundary_loops=None, allow_topology=False,
               reject_wire_edges=True, tolerance=1e-5):
    """Check local edit evidence. Inputs are snapshots; returns issue codes.

    `allowed_bbox` is ((xmin,xmax),(ymin,ymax),(zmin,zmax)); both ends of a
    changed vertex must lie inside it. `vertex_map` explicitly maps old local
    indices to new local indices when coordinates move. Without it, only
    uniquely coincident vertices are matched; ambiguity is reported. Expected
    selection, edge pairs, and boundary rings use post-edit 3D anchor points.
    A boundary expectation is exact for the entire captured mesh.
    """
    if (not isfinite(tolerance) or tolerance < 0 or
            (max_motion is not None and
             (not isfinite(max_motion) or max_motion < 0))):
        raise ValueError("tolerances must be finite and nonnegative")
    if allowed_bbox is not None and (len(allowed_bbox) != 3 or
                                     any(len(axis) != 2 or
                                         not all(isfinite(x) for x in axis) or
                                         axis[0] > axis[1]
                                         for axis in allowed_bbox)):
        raise ValueError("allowed_bbox must contain three finite ordered ranges")
    issues = []
    if vertex_map is None:
        mapping = _coordinate_map(before, after, tolerance, issues)
    else:
        mapping = dict(vertex_map)
        if (any(not isinstance(i, int) or i < 0 or i >= len(before.vertices)
                for i in mapping) or
            any(not isinstance(j, int) or j < 0 or j >= len(after.vertices)
                for j in mapping.values()) or
                len(set(mapping.values())) != len(mapping)):
            raise ValueError("vertex_map must be one-to-one with valid indices")
    old_unmatched = set(range(len(before.vertices))) - set(mapping)
    new_unmatched = set(range(len(after.vertices))) - set(mapping.values())
    if max_motion is not None and (old_unmatched or new_unmatched):
        issues.append("motion_unmapped")
    for i, j in mapping.items():
        old, new = before.vertices[i], after.vertices[j]
        displacement = dist(old, new)
        if max_motion is not None and displacement > max_motion + tolerance:
            issues.append("motion_limit")
        if allowed_bbox is not None and displacement > tolerance and not (
            _within(old, allowed_bbox, tolerance) and _within(new, allowed_bbox, tolerance)
        ):
            issues.append("outside_allowed_bbox")
    if allowed_bbox is not None and any(
        not _within(before.vertices[i], allowed_bbox, tolerance) for i in old_unmatched
    ) or allowed_bbox is not None and any(
        not _within(after.vertices[j], allowed_bbox, tolerance) for j in new_unmatched
    ):
        issues.append("outside_allowed_bbox")
    mapped_edges = {frozenset(mapping[i] for i in edge)
                    for edge in before.edges if all(i in mapping for i in edge)}
    mapped_faces = Counter(_face_key(tuple(mapping[i] for i in face))
                           for face in before.faces if all(i in mapping for i in face))
    after_faces = Counter(_face_key(face) for face in after.faces)
    changed_topology = (old_unmatched or new_unmatched or
                        len(mapped_edges) != len(before.edges) or
                        mapped_edges != after.edges or
                        sum(mapped_faces.values()) != len(before.faces) or
                        mapped_faces != after_faces)
    if changed_topology and not allow_topology:
        if old_unmatched or new_unmatched:
            issues.append("vertex_set_changed")
        issues.append("connectivity_changed")
    if allowed_bbox is not None:
        # A topology edit can move no vertices at all. Inspect every endpoint
        # of changed edges and faces in both old and new snapshots. Edges and
        # faces with unmapped old vertices were omitted from mapped_* above,
        # so inspect their entire old elements separately.
        added_edges = after.edges - mapped_edges
        removed_edges = mapped_edges - after.edges
        changed_old_faces = mapped_faces - after_faces
        changed_new_faces = after_faces - mapped_faces
        outside = any(not _within(after.vertices[i], allowed_bbox, tolerance)
                      for edge in added_edges | removed_edges for i in edge)
        for edge in before.edges:
            if not all(i in mapping for i in edge) and any(
                not _within(before.vertices[i], allowed_bbox, tolerance) for i in edge
            ):
                outside = True
        for face in before.faces:
            if not all(i in mapping for i in face):
                if any(not _within(before.vertices[i], allowed_bbox, tolerance)
                       for i in face):
                    outside = True
            else:
                key = _face_key(tuple(mapping[i] for i in face))
                if changed_old_faces[key] and any(
                    not _within(before.vertices[i], allowed_bbox, tolerance) for i in face
                ):
                    outside = True
        for face in after.faces:
            if changed_new_faces[_face_key(face)] and any(
                not _within(after.vertices[i], allowed_bbox, tolerance) for i in face
            ):
                outside = True
        if outside:
            issues.append("outside_allowed_bbox")
    counts = edge_face_counts(after)
    wires = sum(n == 0 for n in counts.values())
    if reject_wire_edges and wires:
        issues.append("wire_edges")
    if any(n > 2 for n in counts.values()):
        issues.append("nonmanifold_edges")
    try:
        if expected_selected is not None:
            wanted = {_anchor(after, point, tolerance) for point in expected_selected}
            if after.selected != wanted:
                issues.append("selection_mismatch")
        for a, b in expected_pairs:
            if frozenset((_anchor(after, a, tolerance), _anchor(after, b, tolerance))) not in after.edges:
                issues.append("pair_not_connected")
        if expected_boundary_loops is not None:
            actual = {frozenset(frozenset((a, b)) for a, b in
                     zip(loop, loop[1:] + loop[:1])) for loop in boundary_loops(after)}
            wanted = set()
            for ring in expected_boundary_loops:
                indices = tuple(_anchor(after, point, tolerance) for point in ring)
                if len(indices) < 3 or len(set(indices)) != len(indices):
                    raise ValueError("boundary ring needs distinct vertices")
                wanted.add(frozenset(frozenset((a, b)) for a, b in
                           zip(indices, indices[1:] + indices[:1])))
            if actual != wanted:
                issues.append("boundary_loops_mismatch")
    except ValueError:
        issues.append("anchor_or_boundary_ambiguous")
    unique_issues = tuple(dict.fromkeys(issues))
    return Report(not unique_issues, unique_issues, {
        "vertices": len(after.vertices), "edges": len(after.edges),
        "faces": len(after.faces), "wire_edges": wires,
        "boundary_edges": sum(n == 1 for n in counts.values()),
        "matched_vertices": len(mapping),
    })
