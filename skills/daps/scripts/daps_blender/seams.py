"""Topology-only test of a proposed seam. No mutation or automatic path completion."""
from collections import defaultdict
from .dispatch import require


def graph(edges):
    """Inspect an edge_id -> (a,b) graph. Vertex order comes from incidence, not numeric IDs."""
    adjacency = defaultdict(list)
    seen = set()
    for index, pair in edges.items():
        require(type(index) is int and index >= 0 and len(pair) == 2 and
                all(type(v) is int and v >= 0 for v in pair), "invalid edge")
        a, b = pair
        key = frozenset(pair)
        require(a != b and key not in seen, "collapsed or duplicate edge")
        seen.add(key)
        adjacency[a].append((b, index))
        adjacency[b].append((a, index))
    todo, count = set(adjacency), 0
    while todo:
        queue = [todo.pop()]
        count += 1
        while queue:
            for v, _ in adjacency[queue.pop()]:
                if v in todo:
                    todo.remove(v)
                    queue.append(v)
    ends = sorted(v for v, links in adjacency.items() if len(links) == 1)
    branches = sorted(v for v, links in adjacency.items() if len(links) > 2)
    kind = "ambiguous"
    if count == 1 and not branches:
        kind = "open" if len(ends) == 2 else "closed"
    return dict(components=count, endpoints=ends, branches=branches, kind=kind), adjacency


def order(edges, start, *, toward=None):
    """Open paths need a start endpoint. A cycle needs a starting edge in the intended direction."""
    report, adjacency = graph(edges)
    require(report["kind"] != "ambiguous", "branch, gap or empty seam")
    require(type(start) is int and start in adjacency and
            (not report["endpoints"] or start in report["endpoints"]), "choose a start endpoint")
    require(toward is None or type(toward) is int, "invalid direction")
    used, vertices, ordered = set(), [start], []
    while len(used) < len(edges):
        ways = [(v, e) for v, e in adjacency[vertices[-1]] if e not in used]
        if not used and toward is not None:
            ways = [(v, e) for v, e in ways if v == toward]
        require(len(ways) == 1, "choose the next vertex to specify direction")
        v, e = ways[0]
        vertices.append(v)
        used.add(e)
        ordered.append(e)
    return dict(kind=report["kind"], vertices=vertices, edges=ordered, state="needs_visual_review")


def inspect(mesh, edge_ids, *, token, scope, locked=(), hidden=(), start=None, toward=None):
    """Check a static uv_mesh.Mesh and a same-token face scope. Only internal ordinary seams here."""
    require(mesh.token == token and token, "stale mesh or transform")
    require(edge_ids and len(set(edge_ids)) == len(edge_ids) and
            all(type(e) is int and 0 <= e < len(mesh.edges) for e in edge_ids), "invalid edge IDs")
    require(scope and all(type(f) is int and 0 <= f < len(mesh.normals) for f in [*scope, *locked]),
            "invalid face scope")
    region, locks, occluded = set(scope), set(locked), set(hidden)
    require(occluded <= set(edge_ids), "visibility from another edge set")
    blocked = {}
    pairs = {}
    for e in edge_ids:
        pairs[e] = tuple(map(int, mesh.edges[e]))
        neighbors = {int(mesh.faces[i]) for i in mesh.links[e]}
        if len(mesh.links[e]) != 2 or len(neighbors) != 2 or e in mesh.bad_winding:
            blocked[e] = "not_an_ordinary_shared_edge"
        elif neighbors & mesh.bad_faces:
            blocked[e] = "damaged_face"
        elif neighbors & locks:
            blocked[e] = "locked"
        elif not neighbors <= region:
            blocked[e] = "outside_scope"
        elif e in occluded:
            blocked[e] = "occluded"
    shape, _ = graph(pairs)
    result = dict(token=token, graph=shape, blocked=blocked, state="reselect", chain=None)
    if blocked or shape["kind"] == "ambiguous":
        return result
    if start is None or (shape["kind"] == "closed" and toward is None):
        result["state"] = "needs_direction"
        return result
    result["chain"] = order(pairs, start, toward=toward)
    result["state"] = "needs_visual_review"
    return result
