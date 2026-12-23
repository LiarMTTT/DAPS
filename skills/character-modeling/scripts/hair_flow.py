"""Read-only hair study on one version of an indexed mesh. No coordinate, index or UV export.

Use world positions, polygon indices, per-polygon corner UVs and slot names, in matching
order. Shared vertices, shared edges, UV charts and coincident draw layers are distinct
observations. No assumption that a connected set equals one designed lock.
"""
from collections import Counter, defaultdict
from math import acos, degrees, dist, isfinite
from numbers import Integral


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def components(graph):
    left = set(graph)
    result = []
    # Input order gives stable numbering, including many small, isolated pieces.
    for seed in sorted(graph):
        if seed not in left:
            continue
        left.remove(seed)
        group = [seed]
        for u in group:
            fresh = graph[u] & left
            left.difference_update(fresh)
            group.extend(sorted(fresh))
        result.append(sorted(group))
    return result


def edges(face):
    for a, b in zip(face, (*face[1:], face[0])):
        yield min(a, b), max(a, b)


def edge_graph(indices):
    adjacent = defaultdict(set)
    for a, b in indices:
        adjacent[a].add(b)
        adjacent[b].add(a)
    return adjacent


def path_metrics(centers):
    """Measure along the ring centers, including bends that turn back on the up axis."""
    spans = [dist(a, b) for a,b in zip(centers, centers[1:])]
    directions = [tuple((y-x)/step for x,y in zip(a,b)) if step else None
                  for a,b,step in zip(centers, centers[1:], spans)]
    turns = []
    for a,b in zip(directions, directions[1:]):
        if a is None or b is None:
            turns.append(None)
        else:
            dot = sum(x*y for x,y in zip(a,b))
            turns.append(round(degrees(acos(min(1., max(-1., dot)))), 3))
    return dict(spacing=[round(v,7) for v in spans], turn_deg=turns)


def cycle_profile(boundary, incident, faces, points, up):
    """Validate two ends and walk opposite edges. Fail closed on branches/poles."""
    graph = edge_graph(boundary)
    if not graph or any(len(n) != 2 for n in graph.values()):
        return None
    ends = components(graph)
    if len(ends) != 2 or len(ends[0]) != len(ends[1]):
        return None
    ends.sort(key=lambda v: -sum(points[i][up] for i in v))
    start = set(ends[0])
    ring = {e for e in boundary if e[0] in start}
    count = len(ring)
    seen, used, profile, centers = set(), set(), [], []
    while ring:
        nodes = edge_graph(ring)
        if len(ring) != count or len(nodes) != count or used.intersection(nodes):
            return None
        if any(len(n) != 2 for n in nodes.values()) or len(components(nodes)) != 1:
            return None
        used.update(nodes)
        centers.append(tuple(sum(points[v][k] for v in sorted(nodes)) / count for k in range(3)))
        profile.append(round(sum(dist(points[a], points[b]) for a, b in sorted(ring)), 7))
        following = set()
        advance = {f for e in ring for f in incident[e]} - seen
        if not advance:
            if set(nodes) != set(ends[1]) or len(seen) != len(faces):
                return None
            return dict(sides=count, rows=len(profile), perimeter=profile, **path_metrics(centers))
        if len(advance) != count:
            return None
        for f in advance:
            opposite = [e for e in edges(faces[f]) if not set(e).intersection(nodes)]
            if len(opposite) != 1:
                return None
            following.add(opposite[0])
        ring = following
        seen.update(advance)
    return None


def section_counts(ids, faces, value, fractions):
    """Trace independent transverse segments at *relative* levels, high to low.

    Shared edge IDs keep coincident but unconnected sheets separate. Return None for
    a cut with a saddle rather than joining arbitrary pairs. Parallel rows exactly
    on a plane use the upper half-open side. Counts refer to pieces, not strands.
    """
    values = [value(i, a) for i in ids for a in faces[i]]
    top, bottom = max(values), min(values)
    if top == bottom:
        return [None for _ in fractions]
    out = []
    for t in fractions:
        cut = top - t * (top - bottom)
        adj = defaultdict(set)
        for i in ids:
            hits = [(a, b) for a, b in edges(faces[i]) if (value(i, a) < cut) != (value(i, b) < cut)]
            if not hits:
                continue
            if len(hits) != 2:
                out.append(None)
                break
            a, b = hits
            adj[a].add(b)
            adj[b].add(a)
        else:
            out.append(len(components(adj)) if all(len(n) <= 2 for n in adj.values()) else None)
    return out


def describe(points, faces, corner_uv, slots, *, up=2, uv_tolerance=1e-5,
             fractions=(.23, .41, .58, .70, .81, .88, .948), position_digits=5, uv_digits=6):
    """Measure one real input. Position units, tolerance and upward axis belong to the input."""
    require(up in (0, 1, 2) and isfinite(uv_tolerance) and uv_tolerance >= 0, 'axis or tolerance')
    fractions = tuple(fractions)
    require(all(0 < t < 1 for t in fractions), 'use internal planes')
    require(len(faces) == len(slots) == len(corner_uv) > 0, 'different polygon counts')
    xyz = [tuple(map(float, v)) for v in points]
    require(all(len(v) == 3 and all(map(isfinite, v)) for v in xyz), 'nonfinite or missing point')
    links = defaultdict(set)
    uses = defaultdict(list)
    loop = []
    passes = defaultdict(Counter)
    for i, f in enumerate(faces):
        require(len(f) == len(corner_uv[i]) and len(f) >= 3 and len(set(f)) == len(f), 'face/corner mismatch')
        require(all(isinstance(a, Integral) and 0 <= a < len(xyz) for a in f), 'index outside source')
        uv = {a: tuple(map(float, p)) for a, p in zip(f, corner_uv[i])}
        require(all(len(p) == 2 and all(map(isfinite, p)) for p in uv.values()), 'invalid corner UV')
        loop.append(uv)
        # Multiplicity matters. Match the UV with each point before sorting. This is
        # an observation only, never a replacement for material or winding checks.
        key = tuple(sorted(tuple(round(x, position_digits) for x in xyz[a]) +
                           tuple(round(x, uv_digits) for x in uv[a]) for a in f))
        passes[str(slots[i])][key] += 1
        for a, b in edges(f):
            links[a].add(b)
            links[b].add(a)
            uses[a, b].append(i)
    shared = []
    materials = sorted(passes)
    for k, p in enumerate(materials):
        for q in materials[k + 1:]:
            pairs = sum((passes[p] & passes[q]).values())
            if pairs:
                shared.append(dict(slots=[p, q], faces=pairs, complete=passes[p] == passes[q]))
    regions = components(links)
    membership = {v: i for i, group in enumerate(regions) for v in group}
    partition = [dict() for _ in regions]
    for i, f in enumerate(faces):
        partition[membership[f[0]]][i] = f
    report = []
    for vertices, part in zip(regions, partition):
        common = {i: set() for i in part}
        chart = {i: set() for i in part}
        borders, branches = [], []
        for e in {e for f in part.values() for e in edges(f)}:
            owners = uses[e]
            if len(owners) != 2:
                (borders if len(owners) == 1 else branches).append(e)
                continue
            a, b = owners
            common[a].add(b)
            common[b].add(a)
            if all(abs(x-y) <= uv_tolerance for v in e for x,y in zip(loop[a][v], loop[b][v])):
                chart[a].add(b)
                chart[b].add(a)
        groups = components(common)
        strips = components(chart)
        ngon = Counter(map(len, part.values()))
        ring = None
        if not branches and set(ngon) == {4} and len(groups) == 1:
            ring = cycle_profile(borders, uses, part, xyz, up)
        measure = dict(vertices=len(vertices), polygons=len(part), types=dict(ngon),
                       slots=dict(Counter(str(slots[i]) for i in part)), open_edges=len(borders),
                       multi_edges=len(branches), edge_sets=sorted(map(len, groups), reverse=True),
                       uv_charts=sorted(map(len, strips), reverse=True), equal_ring_run=ring,
                       section_count=section_counts(part, faces, lambda i, v: xyz[v][up], fractions)
                       if not branches else None)
        report.append(measure)
    return dict(schema='daps.hair.observation.1', vertices=len(points), polygons=len(faces),
                unused_vertices=len(points)-len(links), fractions=list(fractions),
                matching_slots=shared, regions=report,
                tolerance=dict(position_digits=position_digits, uv_digits=uv_digits, uv_seam=uv_tolerance),
                up=up, writes_mesh=False, signoff=None)
