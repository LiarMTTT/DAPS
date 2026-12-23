"""Single-tile UV analysis on Blender's actual loop triangles. No scene edits."""
from collections import defaultdict

import numpy as np

from uv_mesh import clusters, fingerprint, require


def cross(a, b):
    return a[..., 0]*b[..., 1] - a[..., 1]*b[..., 0]


def candidates(points, padding=0., cap=8_000_000):
    """Sweep AABBs, returning pairs in chunks. Stop, never certify a partial scan."""
    lo = points.min(axis=1)
    hi = points.max(axis=1)
    order = np.argsort(lo[:, 0])
    left = lo[order, 0]
    end = np.searchsorted(left, hi[order, 0]+padding, side='right')
    total = 0
    for start in range(0, len(order), 128):
        stop = min(len(order), start+128)
        idx = np.arange(start, stop)
        counts = end[idx]-idx-1
        n = int(counts.sum())
        if not n:
            continue
        total += n
        require(total <= cap*12 and n < cap, 'dense UV sweep: isolate a smaller region')
        i = np.repeat(idx, counts)
        j = i+1+np.arange(n)-np.repeat(counts.cumsum()-counts, counts)
        a, b = order[i], order[j]
        mask = (lo[a, 1] <= hi[b, 1]+padding) & (lo[b, 1] <= hi[a, 1]+padding)
        if mask.any():
            yield a[mask], b[mask]


def overlaps(tri, valid, tol=1e-10):
    """Strict separating-axis test. Shared corners and tangent edges are permitted."""
    result = []
    tested = 0
    for a, b in candidates(tri):
        mask = valid[a] & valid[b]
        a, b = a[mask], b[mask]
        tested += len(a)
        require(tested < 8_000_000, 'overlap budget exceeded, split review by atlas')
        for reverse in (False, True):
            p, q = (b, a) if reverse else (a, b)
            for k in range(3):
                x = tri[p, k]
                d = tri[p, (k+1) % 3] - x
                side = cross(d, tri[p, (k+2) % 3]-x)
                dist = cross(d[:, None], tri[q] - x[:, None]) * np.sign(side[:, None])
                mask = dist.max(axis=1) > tol*np.linalg.norm(d, axis=1)
                a, b, p, q = a[mask], b[mask], p[mask], q[mask]
                if not len(a):
                    break
            if not len(a):
                break
        result.extend(np.column_stack((a, b)).tolist())
        require(len(result) <= 200_000, 'extensive overlaps, isolate a smaller region')
    return result


def near_pairs(segments, groups, pixels, gap):
    """Island edge pairs closer than the requested clearance, distances in pixels."""
    pairs = {}
    for a, b in candidates(segments, gap/pixels):
        keep = groups[a] != groups[b]
        a, b = a[keep], b[keep]
        if not len(a):
            continue
        dist = np.full(len(a), np.inf)
        crosses = np.ones(len(a), dtype=bool)
        for p, q in ((a, b), (b, a)):
            x = segments[p, 0]
            v = segments[p, 1]-x
            w = segments[q]-x[:, None]
            sides = cross(v[:, None], w)
            crosses &= (sides[:, 0]*sides[:, 1] < 0)
            t = np.sum(w*v[:, None], axis=2) / np.maximum(1e-30, (v*v).sum(1)[:, None])
            delta = w-np.clip(t, 0, 1)[:, :, None]*v[:, None]
            dist = np.minimum(dist, np.linalg.norm(delta, axis=2).min(axis=1)*pixels)
        dist[crosses] = 0
        for k in np.flatnonzero(dist < gap-1e-5):
            pair = tuple(sorted((int(groups[a[k]]), int(groups[b[k]]))))
            pairs[pair] = min(pairs.get(pair, float('inf')), float(dist[k]))
    return [dict(islands=list(k), pixels=v) for k, v in sorted(pairs.items())]


def seam_graph(mesh, cuts):
    links = defaultdict(set)
    for a, b in mesh.edges[sorted(cuts)]:
        links[int(a)].add(int(b))
        links[int(b)].add(int(a))
    return dict(components=len(clusters(links, links.keys())),
                branches=sorted(i for i in links if len(links[i]) > 2),
                ends=sorted(i for i in links if len(links[i]) == 1))


def audit(mesh, layer, size=2048, padding=8, eps=1e-6):
    require(layer in mesh.uv, 'missing requested UV layer')
    require(type(size) is int and 64 <= size <= 8192 and type(padding) is int and
            0 <= padding < size/4 and 0 <= eps <= 1e-4, 'invalid resolution, padding or tolerance')
    uv = mesh.uv[layer].astype(float)
    require(np.isfinite(uv).all(), 'nonfinite UV')
    tri = uv[mesh.tris]
    signed = cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])*.5
    areas = abs(signed)
    valid = areas > 1e-14
    adj = [[] for _ in mesh.normals]
    cuts = set()
    borders = []
    for e, loops in enumerate(mesh.links):
        if len(loops) != 2 or e in mesh.bad_winding:
            borders.extend(loops)
            continue
        a, b = loops
        # Compare both ends in the same vertex order.
        if (abs(uv[a]-uv[mesh.next[b]]).max() > eps or abs(uv[b]-uv[mesh.next[a]]).max() > eps):
            borders.extend(loops)
            cuts.add(e)
        else:
            i, j = int(mesh.faces[a]), int(mesh.faces[b])
            adj[i].append(j)
            adj[j].append(i)
    groups = clusters(adj)
    island = np.empty(len(adj), dtype=int)
    for k, group in enumerate(groups):
        island[group] = k
    internal = {e for e in cuts if len({island[mesh.faces[l]] for l in mesh.links[e]}) == 1}
    marked = set(np.flatnonzero(mesh.seams).tolist())
    out = np.flatnonzero(((uv < -eps) | (uv > 1+eps)).any(axis=1))
    overlaps_found = overlaps(tri, valid)
    border = np.asarray(borders, dtype=int)
    clearance = near_pairs(np.stack([uv[border], uv[mesh.next[border]]], axis=1),
                           island[mesh.faces[border]], size, 2*padding)
    outside = float(min(uv.min(), 1-uv.max())*size)
    density = np.sqrt(areas/np.maximum(1e-30, mesh.area))*size
    xyz = mesh.xyz[mesh.verts[mesh.tris]].astype(float)
    legs = xyz[:, 1:]-xyz[:, :1]
    length = np.maximum(1e-30, np.linalg.norm(legs[:, 0], axis=1))
    first = (tri[:, 1]-tri[:, 0])/length[:, None]
    proj = (legs[:, 0]*legs[:, 1]).sum(1)/length
    second = (tri[:, 2]-tri[:, 0]-proj[:, None]*first) * (length/np.maximum(1e-30, 2*mesh.area))[:, None]
    sigma = np.linalg.svd(np.stack([first, second], axis=1), compute_uv=False)
    stretch = sigma[:, 0]/np.maximum(sigma[:, 1], 1e-30)
    flipped = np.flatnonzero((signed < 0) & valid)
    blocking = dict(zero_area=int((~valid).sum()), reversed=len(flipped),
                    outside=len(out), overlap=len(overlaps_found), close_pairs=len(clearance),
                    margin=int(outside+1e-5 < padding), bad_geometry=len(mesh.bad_faces),
                    winding=len(mesh.bad_winding), multi_edges=int((mesh.degree > 2).sum()))
    by_island = island[mesh.tri_faces]
    world_area = np.bincount(by_island, weights=mesh.area, minlength=len(groups))
    uv_area = np.bincount(by_island, weights=areas, minlength=len(groups))
    islands = [dict(id=k, faces=g, area=float(uv_area[k]),
                    px_per_unit=float(size*np.sqrt(uv_area[k]/max(world_area[k], 1e-30))))
               for k, g in enumerate(groups)]
    return dict(status='blocked' if any(blocking.values()) else 'needs_visual_review',
                blocking=blocking, layer=layer, token=mesh.token, geometry=mesh.geometry,
                uv_sha256=fingerprint(mesh.geometry, layer, mesh.uv[layer]),
                size=size, padding=padding, tolerance=eps, border_px=outside,
                island_count=len(groups), islands=islands, sum_uv_area=float(areas.sum()),
                open_edges=np.flatnonzero(mesh.degree == 1).tolist(),
                cross_island=sorted(cuts-internal), inner_slits=sorted(internal),
                marked=sorted(marked), marked_continuous=sorted(e for e in marked-cuts if mesh.degree[e] == 2),
                unmarked_cuts=sorted(cuts-marked), cut_graph=seam_graph(mesh, cuts),
                zero_triangles=np.flatnonzero(~valid).tolist(), reversed_triangles=flipped.tolist(),
                outside_loops=out.tolist(), overlaps=overlaps_found, near_islands=clearance,
                px_per_unit_p05_p50_p95=np.percentile(density, [5, 50, 95]).tolist(),
                stretch_p50_p95_max=np.percentile(stretch, [50, 95, 100]).tolist(),
                worst_stretch_faces=np.unique(mesh.tri_faces[np.argsort(stretch)[-10:]]).tolist(),
                triangle_faces=mesh.tri_faces.tolist())
