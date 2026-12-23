"""Ordered edge taps on a static Blender mesh. No path filling or scene mutation."""
import math
import numpy as np

from . import seams
from .dispatch import project, require
from .selection import capture_key, digest, ids, independent, stamp

# Pixels at top left are positive right/down. Clip coordinates use Blender's -1..1 depth.
def camera(matrix, size, token):
    require(len(size) == 2 and all(type(x) is int and 0 < x <= 65536 for x in size), 'invalid viewport')
    p = np.asarray(matrix, dtype=float)
    require(p.shape == (4, 4) and np.isfinite(p).all() and np.linalg.cond(p) < 1e13, 'invalid view matrix')
    ray = np.linalg.solve(p, np.array([[0, 0, -1, 1], [0, 0, 1, 1.]], float).T).T
    require(np.min(ray[:, 3]) > 0, 'invalid clip planes')
    a, b = ray[:, :3]/ray[:, 3:4]
    info = dict(size=list(size), coordinate_space='normalized_top_left', perspective_matrix=p.tolist(),
                forward=((b-a)/np.linalg.norm(b-a)).tolist(), token=token)
    info['capture_id'] = capture_key(info)
    return info


def ortho(center, yaw, pitch, width, size, depth, token):
    """Explicit orthographic crop; width and full depth are in world units."""
    require(min(depth, width) > 0 and abs(pitch) < 90, 'invalid orthographic crop')
    a, b = np.radians([yaw, pitch])
    right = np.array([np.cos(a), np.sin(a), 0.])
    front = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    p = np.eye(4)
    p[:3, :3] = np.stack((right, np.cross(front, right), -front)) * np.array(
        [2/width, 2*size[0]/(size[1]*width), 2/depth])[:, None]
    p[:3, 3] = -p[:3, :3] @ np.asarray(center)
    return camera(p, size, token)


def segment_distance(xy, a, b):
    v = b-a
    length2 = float(v@v)
    if length2 < 1e-8:
        return math.inf, 0.
    t = float((xy-a)@v)/length2
    return float(np.linalg.norm(xy-(a+min(1., max(0., t))*v))), t


class Projection:
    """Intersect all depth layers, including coincident faces. No nearest-vertex fallback."""

    def __init__(self, mesh, capture, blocker=None):
        self.m, self.view, self.blocker = mesh, capture, blocker
        require(capture == camera(capture['perspective_matrix'], capture['size'], mesh.token),
                'view and mesh do not match')
        self.size = np.array(capture['size'], dtype=float)
        self.matrix = np.array(capture['perspective_matrix'])
        self.inv = np.linalg.inv(self.matrix)
        self.xyz = mesh.xyz.astype(float)
        self.diagonal = float(np.linalg.norm(np.ptp(self.xyz, axis=0)))
        require(self.diagonal > 0, 'collapsed object')
        self.eps = self.diagonal*1e-7
        self.tri = mesh.verts[mesh.tris]
        clip = self.xyz @ self.matrix[:, :3].T + self.matrix[:, 3]
        w = clip[:, 3]
        ndc = clip[:, :3]/np.where(w > 0, w, 1.)[:, None]
        self.w, self.z = w, ndc[:, 2]
        self.xy = (.5 + ndc[:, :2]*[.5, -.5])*self.size
        self.inside = (w > 0) & (abs(ndc).max(1) <= 1)
        # Projected AABBs are a broad phase only. Include triangles crossing the eye plane.
        tr = self.xy[self.tri]
        self.lo, self.hi = tr.min(1)-1e-6, tr.max(1)+1e-6
        crossing = np.any(w[self.tri] <= 0, axis=1)
        self.lo[crossing], self.hi[crossing] = -np.inf, np.inf
        self.cache = {}

    def ray(self, xy):
        x, y = np.asarray(xy)/self.size
        p = np.array([[2*x-1, 1-2*y, z, 1] for z in (-1., 1.)]) @ self.inv.T
        require(np.min(p[:, 3]) > 0, 'invalid viewport ray')
        a, b = p[:, :3]/p[:, 3:4]
        length = float(np.linalg.norm(b-a))
        return a, (b-a)/length, length

    def cast(self, xy):
        key = tuple(map(float, xy))
        if key in self.cache:
            return self.cache[key]
        x, y = key
        require(0 <= x <= self.size[0] and 0 <= y <= self.size[1], 'sample outside image')
        o, d, distance = self.ray(key)
        idx = np.flatnonzero((self.lo[:, 0] <= x) & (x <= self.hi[:, 0]) &
                             (self.lo[:, 1] <= y) & (y <= self.hi[:, 1]))
        a, b, c = self.xyz[self.tri[idx]].transpose(1, 0, 2)
        ab, ac = b-a, c-a
        p = np.cross(d, ac)
        det = np.sum(ab*p, axis=1)
        denom = np.where(abs(det) > self.diagonal**2*1e-15, det, np.nan)
        delta = o-a
        u = np.sum(delta*p, axis=1)/denom
        q = np.cross(delta, ab)
        v = (q @ d)/denom
        t = np.sum(q*ac, axis=1)/denom
        ok = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1.0000001) & (t >= 0) & (t <= distance)
        chosen = np.flatnonzero(ok)
        layers = []
        for j in chosen[np.argsort(t[chosen])]:
            f = int(self.m.tri_faces[idx[j]])
            if not layers or t[j]-layers[-1]['depth'] > self.eps:
                pos = o+d*t[j]
                pixel = np.array(project(pos.tolist(), self.view))*self.size
                layers.append(dict(depth=float(t[j]), world=pos.tolist(), faces=[], facing=[],
                                   error_px=float(np.linalg.norm(pixel-key))))
            hit = layers[-1]
            if f not in hit['faces']:
                hit['faces'].append(f)
                hit['facing'].append(float(-self.m.normals[f]@d))
        if layers and self.blocker is not None:
            other = self.blocker(o, d, layers[0]['depth']+self.eps)
            if other:
                layers[0]['obstructed_by'] = other
        self.cache[key] = layers
        return layers

    def world_pixel(self, pos):
        clip = self.matrix @ [*pos, 1]
        shifted = clip.copy()
        shifted[0] += 2*clip[3]/self.size[0]
        q = self.inv @ shifted
        return float(np.linalg.norm(q[:3]/q[3]-pos))

    def crossings(self, ii, adjacent):
        """Find narrow occluders on the same mesh between the regular probes.

        Screen barycentrics and NDC depth are affine along a projected line. Intersect
        its parameter interval with the triangle, near plane and in-front half-spaces.
        The caller still requires an independent 3D ray hit at the interval midpoint.
        """
        p, q = self.xy[ii]
        candidates = np.flatnonzero((self.lo <= np.maximum(p, q)).all(1) &
                                    (self.hi >= np.minimum(p, q)).all(1))
        seen = set()
        for k in candidates:
            if self.m.tri_faces[k] in adjacent:
                continue
            vertices = self.tri[k]
            if min(self.w[vertices]) <= 0:
                continue  # Eye-plane straddlers remain covered by the ordinary ray tests.
            a, b, c = self.xy[vertices]
            basis = np.stack((b-a, c-a), axis=1)
            if abs(np.linalg.det(basis)) < 1e-9:
                continue
            u, v = np.linalg.solve(basis, np.stack((p-a, q-a), axis=1))
            weights = np.stack((1-u-v, u, v))
            depth = self.z[vertices] @ weights
            lo, hi = 0., 1.
            for start, end in (*weights, depth+1, self.z[ii]-depth):
                if max(start, end) < -1e-11:
                    hi = -1
                    break
                if start < 0 <= end:
                    lo = max(lo, float(start/(start-end)))
                if end < 0 <= start:
                    hi = min(hi, float(start/(start-end)))
            if hi-lo > 1e-7:
                pos = round((lo+hi)*.5, 10)
                if pos not in seen:
                    seen.add(pos)
                    yield pos

    def probe(self, edge, adjacent):
        """Require clear first hits along the segment, not just at an endpoint."""
        ii = self.m.edges[edge]
        summary = dict(capture_id=self.view['capture_id'], clear=False, probes=0, max_px=0.)
        if not self.inside[ii].all():
            return dict(summary, reason='clipped')
        a, b = self.xyz[ii]
        length = np.linalg.norm(np.diff(self.xy[ii], axis=0))
        if length < 2:
            return dict(summary, reason='foreshortened')
        count = max(3, min(65, int(math.ceil(length/6))))
        # Space the taps in screen pixels even in perspective.
        for t in [*((np.arange(count)+.5)/count), *self.crossings(ii, adjacent)]:
            w0, w1 = self.w[ii]
            s = t*w0/((1-t)*w1+t*w0)
            pos = a+(b-a)*s
            xy = np.array(project(pos.tolist(), self.view))*self.size
            layers = self.cast(xy)
            summary['probes'] += 1
            if not layers or 'obstructed_by' in layers[0]:
                return dict(summary, reason='occluded', at=xy.tolist())
            hit = layers[0]
            summary['max_px'] = max(summary['max_px'], hit['error_px'])
            if (not set(hit['faces']) <= adjacent or np.linalg.norm(pos-hit['world']) > self.eps*2 or
                    hit['error_px'] > .25):
                return dict(summary, reason='occluded', at=xy.tolist(), first=hit['faces'])
            if min(hit['facing']) <= .025:
                return dict(summary, reason='backface_or_grazing', at=xy.tolist())
        return dict(summary, clear=True)


def neighbors(mesh, e):
    return set(int(mesh.faces[i]) for i in mesh.links[e])


def point_choice(lens, coord, allowed, locks, radius):
    """One deliberate tap per edge. Keep full depth even on misses and rejected choices."""
    m = lens.m
    xy = np.asarray(coord, dtype=float)*lens.size
    require(xy.shape == (2,) and np.isfinite(xy).all(), 'invalid sample')
    layers = lens.cast(xy)
    out = dict(xy=xy.tolist(), layers=layers, options=[], edge=None)
    if not layers:
        return dict(out, reason='miss')
    hit = layers[0]
    faces = set(hit['faces'])
    if 'obstructed_by' in hit:
        return dict(out, reason='occluded')
    if faces & locks:
        return dict(out, reason='locked')
    if not faces <= allowed:
        return dict(out, reason='outside_scope')
    if min(hit['facing']) <= .025:
        return dict(out, reason='backface_or_grazing')
    if len(layers) > 1:
        gap = (layers[1]['depth']-hit['depth'])/lens.world_pixel(hit['world'])
        out['gap_px'] = gap
        if gap <= radius or any(allowed.intersection(h['faces']) for h in layers[1:]):
            return dict(out, reason='overlap')
    candidates = set(int(e) for f in faces for e in m.lines[m.slice(f)])
    for e in sorted(candidates):
        pair = m.edges[e]
        if not lens.inside[pair].all():
            continue
        dist, t = segment_distance(xy, *lens.xy[pair])
        if dist <= radius and 0 <= t <= 1:
            out['options'].append(dict(edge=e, distance_px=dist, at=t))
    options = sorted(out['options'], key=lambda row: (row['distance_px'], row['edge']))
    out['options'] = options
    if not options:
        return dict(out, reason='no_edge')
    if len(options) > 1 and options[1]['distance_px']-options[0]['distance_px'] <= max(.5, .25*radius):
        return dict(out, reason='ambiguous_edge')
    e = options[0]['edge']
    near = neighbors(m, e)
    if not faces <= near:
        return dict(out, reason='overlap')
    if near & locks:
        return dict(out, reason='locked')
    if not near <= allowed:
        return dict(out, reason='outside_scope')
    if len(near) != 2 or len(m.links[e]) != 2 or e in m.bad_winding or near & m.bad_faces:
        return dict(out, reason='bad_edge')
    if min(m.normals[f]@(-lens.ray(xy)[1]) for f in near) <= .025:
        return dict(out, reason='backface_or_grazing')
    return dict(out, edge=e)


def connected_fan(mesh, previous, following, vertex, allowed):
    """Sharing a vertex alone is insufficient: two sheets may touch only at that point."""
    wanted = neighbors(mesh, following)
    seen = neighbors(mesh, previous)
    stack = list(seen)
    while stack:
        face = stack.pop()
        if face in wanted:
            return True
        for edge in mesh.lines[mesh.slice(face)]:
            if vertex not in mesh.edges[edge] or edge in mesh.bad_winding or len(mesh.links[edge]) != 2:
                continue
            for f in neighbors(mesh, edge)-seen:
                if f in allowed and f not in mesh.bad_faces and mesh.normals[face] @ mesh.normals[f] > 0:
                    stack.append(f)
                    seen.add(f)
    return False


def reproject(view, hit, allowed):
    world = np.array(hit['world'])
    px = np.array(project(hit['world'], view.view))*view.size
    layers = view.cast(px)
    result = dict(xy=px.tolist(), first=layers[0]['faces'] if layers else [], clear=False)
    if not layers or 'obstructed_by' in layers[0]:
        return result
    front = layers[0]
    drift = float(np.linalg.norm(world-front['world']))
    return dict(result, delta_world=drift, error_px=front['error_px'],
                clear=bool(drift <= view.eps*2 and set(front['faces']) <= set(hit['faces']) & allowed
                           and min(front['facing']) > .025 and front['error_px'] <= .25))


def analyze(mesh, binding, session, scope, locked, lenses, stroke, radius):
    """Only return an oriented path when all taps agree. Never prune, flood or auto-bridge."""
    scope = ids(scope, len(mesh.normals), 'scope')
    locked = ids(locked, len(mesh.normals), 'locked faces')
    require(scope and binding['token'] == mesh.token and binding['protection'] == stamp(scope, locked),
            'stale or empty scope')
    require(1 <= len(lenses) <= 2 and all(p.m is mesh for p in lenses), 'invalid views')
    require(type(radius) in (int, float) and .25 <= radius <= 64, 'invalid brush radius')
    require(isinstance(stroke, list) and 1 <= len(stroke) <= 256 and
            all(isinstance(p, (list, tuple)) and len(p)==2 and
                all(type(x) in (int, float) and 0 <= x <= 1 for x in p) for p in stroke),
            'expected 1..256 normalized top-left points')
    views = [p.view for p in lenses]
    allowed, locks = set(scope), set(locked)
    samples = [point_choice(lenses[0], p, allowed, locks, radius) for p in stroke]
    issues = [dict(reason=s['reason'], sample=i+1) for i,s in enumerate(samples) if s.get('reason')]
    report = dict(schema='daps.selection.1', binding=binding, session=session, scope=scope, locked=locked,
                  views=views, radius=radius, stroke=stroke, samples=samples, issues=issues,
                  state='reselect', chain=None, edges=[], cut_authorized=False, signoff=None)
    if allowed & locks:
        issues.append(dict(reason='protected_scope', faces=sorted(allowed & locks)))
    if len(views)==2 and not independent(*views):
        issues.append(dict(reason='same_view'))
    selected = [s['edge'] for s in samples if s['edge'] is not None]
    if len(selected)<2:
        issues.append(dict(reason='need_more_edges'))
    if len(selected)!=len(set(selected)):
        issues.append(dict(reason='repeat'))
    if not issues:
        pairs = {e:tuple(map(int, mesh.edges[e])) for e in selected}
        g,_ = seams.graph(pairs)
        report['graph'] = g
        if g['branches'] or g['components']!=1 or g['kind']!='open':
            issues.append(dict(reason='branch' if g['branches'] else 'gap_or_loop'))
        else:
            starts = set(pairs[selected[0]]) & set(g['endpoints'])
            if len(starts)!=1:
                issues.append(dict(reason='order'))
            else:
                inspection = seams.inspect(mesh, selected, token=mesh.token, scope=scope,
                                           locked=locked, start=starts.pop())
                chain = inspection['chain']
                if not chain or chain['edges']!=selected:
                    issues.append(dict(reason='order'))
                elif any(not connected_fan(mesh,a,b,v,allowed-locks) for a,b,v in
                         zip(selected,selected[1:],chain['vertices'][1:])):
                    issues.append(dict(reason='disconnected_fan'))
    if not issues:
        for i,s in enumerate(samples):
            try:
                s['projection'] = [reproject(v,s['layers'][0],allowed) for v in lenses]
                if not all(h['clear'] for h in s['projection']):
                    issues.append(dict(sample=i+1,reason='sample_hidden'))
            except ValueError:
                issues.append(dict(sample=i+1,reason='clipped'))
        for e in selected:
            near = neighbors(mesh, e)
            checks = [lens.probe(e, near) for lens in lenses]
            for i,check in enumerate(checks):
                if not check['clear']:
                    issues.append(dict(reason=check['reason'], edge=e, view=i+1))
            report['edges'].append(dict(id=e, vertices=list(pairs[e]), faces=sorted(near), checks=checks))
        if not issues:
            report.update(chain=chain, state='needs_visual_review' if len(views)==2 else 'needs_second_view')
    report['digest'] = digest(report)
    return report
