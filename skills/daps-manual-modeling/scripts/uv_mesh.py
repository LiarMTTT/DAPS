"""Base mesh snapshot shared by UV picking, trials and the offline viewer."""
import base64
from collections import Counter
from hashlib import sha256
import json
import math

import numpy as np


def require(value, message):
    if not value:
        raise ValueError(message)


def column(items, name, width=1, dtype='<i4'):
    data = np.empty(len(items) * width, dtype=dtype)
    items.foreach_get(name, data)
    return data.reshape(-1, width) if width > 1 else data


def fingerprint(*data):
    h = sha256()
    for part in data:
        if isinstance(part, np.ndarray):
            h.update(str((part.dtype.str, part.shape)).encode())
            h.update(part.tobytes())
        else:
            h.update(json.dumps(part, separators=(',', ':'), allow_nan=False).encode())
        h.update(b'\0')
    return h.hexdigest()


def ids(values, size, name):
    require(isinstance(values, list) and all(type(i) is int and 0 <= i < size for i in values),
            f'{name}: invalid indices')
    require(len(set(values)) == len(values), f'{name}: duplicate indices')
    return set(values)


def clusters(adjacency, subset=None):
    unseen = set(range(len(adjacency))) if subset is None else set(subset)
    groups = []
    while unseen:
        todo = [unseen.pop()]
        group = []
        while todo:
            i = todo.pop()
            group.append(i)
            for j in adjacency[i]:
                if j in unseen:
                    unseen.remove(j)
                    todo.append(j)
        groups.append(sorted(group))
    return sorted(groups, key=lambda g: (-len(g), g[0]))


class Mesh:
    """Indices refer to the stored Blender mesh, coordinates to its world transform."""
    def __init__(self, obj):
        require(obj.type == 'MESH' and obj.mode == 'OBJECT' and not obj.data.is_editmode,
                'synchronize the mesh in object mode')
        require(not obj.modifiers and not obj.data.shape_keys and not obj.parent and
                not obj.constraints and not obj.library and not obj.data.library,
                'use an independent static base mesh without deformers or linked data')
        m = obj.data
        self.name = obj.name
        self.source = obj.get('source_sha256', '')
        self.local = column(m.vertices, 'co', 3, '<f4')
        self.matrix = np.array(obj.matrix_world, dtype='<f4')
        self.xyz = self.local @ self.matrix[:3, :3].T + self.matrix[:3, 3]
        require(np.isfinite(self.xyz).all() and len(m.polygons), 'empty or nonfinite mesh')
        self.edges = column(m.edges, 'vertices', 2)
        self.starts = np.append(column(m.polygons, 'loop_start'), np.int32(len(m.loops)))
        self.verts = column(m.loops, 'vertex_index')
        self.lines = column(m.loops, 'edge_index')
        self.faces = np.repeat(np.arange(len(m.polygons), dtype='<i4'), np.diff(self.starts))
        self.next = np.arange(1, len(m.loops)+1, dtype='<i4')
        self.next[self.starts[1:]-1] = self.starts[:-1]
        self.tris = column(m.loop_triangles, 'loops', 3)
        self.tri_faces = self.faces[self.tris[:, 0]]
        self.seams = column(m.edges, 'use_seam', dtype=bool)
        self.slots = column(m.polygons, 'material_index')
        self.uv = {u.name: column(u.uv, 'vector', 2, '<f4') for u in m.uv_layers}
        self.geometry = fingerprint(self.source, self.local, self.matrix, self.edges, self.starts,
                                    self.verts, self.lines, self.tris)
        self.token = fingerprint('daps.mesh.1', self.name, self.geometry, self.seams, self.slots,
                                 [s.name for s in obj.material_slots], m.uv_layers.active_index,
                                 *self.uv, *self.uv.values())
        self.links = [[] for _ in self.edges]
        for loop, edge in enumerate(self.lines):
            self.links[edge].append(loop)
        self.degree = np.array([len(v) for v in self.links], dtype='<i4')
        self.bad_winding = set()
        for e in np.flatnonzero(self.degree == 2):
            a, b = self.links[e]
            if self.verts[a] == self.verts[b]:
                self.bad_winding.add(int(e))
        self.bad_faces = set()
        self.duplicates = []
        lookup = {}
        for f in range(len(self.starts)-1):
            key = tuple(sorted(self.verts[self.slice(f)]))
            if len(set(key)) != len(key):
                self.bad_faces.add(f)
            if key in lookup:
                self.duplicates.append([lookup[key], f])
                self.bad_faces.update((lookup[key], f))
            lookup[key] = f
        a, b, c = self.xyz[self.verts[self.tris]].astype(float).transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        self.area = np.linalg.norm(cross, axis=1)*.5
        self.collapsed = np.unique(self.tri_faces[self.area <= 1e-15]).tolist()
        self.bad_faces.update(self.collapsed)
        self.normals = np.zeros((len(self.starts)-1, 3))
        np.add.at(self.normals, self.tri_faces, cross)
        self.normals /= np.maximum(1e-30, np.linalg.norm(self.normals, axis=1)[:, None])

    def slice(self, f):
        return slice(self.starts[f], self.starts[f+1])

    def adjacent(self, blocked=(), angle=180):
        threshold = math.cos(math.radians(angle)) - 1e-8
        result = [[] for _ in self.normals]
        for e in np.flatnonzero(self.degree == 2):
            if e in blocked or e in self.bad_winding:
                continue
            a, b = (int(self.faces[i]) for i in self.links[e])
            if a in self.bad_faces or b in self.bad_faces:
                continue
            if angle < 180 and self.normals[a] @ self.normals[b] < threshold:
                continue
            result[a].append(b)
            result[b].append(a)
        return result

    def describe(self):
        groups = clusters(self.adjacent())
        return dict(token=self.token, geometry=self.geometry, source_sha256=self.source,
                    object=self.name, vertices=len(self.xyz), edges=len(self.edges),
                    faces=len(self.normals), triangles=len(self.tris),
                    world_bounds=[self.xyz.min(0).tolist(), self.xyz.max(0).tolist()],
                    incidence=dict(sorted(Counter(self.degree.tolist()).items())),
                    open_edges=int((self.degree == 1).sum()), multi_edges=int((self.degree > 2).sum()),
                    loose_edges=int((self.degree == 0).sum()), winding=len(self.bad_winding),
                    duplicate_pairs=len(self.duplicates), collapsed=len(self.collapsed),
                    regions=len(groups), largest=[dict(seed=g[0], count=len(g)) for g in groups[:12]],
                    layers=list(self.uv), space='world, base, no welding')

    def face_info(self, face):
        require(0 <= face < len(self.normals), 'face out of range')
        r = self.slice(face)
        return dict(face=int(face), normal=self.normals[face].tolist(), vertices=self.verts[r].tolist(),
                    edges=[dict(edge=int(e), vertices=self.edges[e].tolist(),
                                faces=[int(self.faces[i]) for i in self.links[e]],
                                winding=e in self.bad_winding, seam=bool(self.seams[e]))
                           for e in self.lines[r]])

    def select(self, seed, rings, angle, locked=(), barriers=()):
        """Expand one seed across safe adjacency, preserving explicit stops."""
        require(type(seed) is int and 0 <= seed < len(self.normals) and seed not in locked and
                seed not in self.bad_faces, 'invalid, damaged or locked seed')
        require(type(rings) is int and 0 <= rings <= len(self.normals) and 0 <= angle <= 180,
                'invalid rings or angle')
        graph = self.adjacent(set(barriers), angle)
        found = frontier = {seed}
        for _ in range(rings):
            frontier = {f for g in frontier for f in graph[g]} - found - set(locked)
            if not frontier:
                break
            found = found | frontier
        return sorted(found)

    def probe(self, view, pixel):
        """All triangle hits at normalized screen coordinates. Larger depth is closer."""
        yaw, pitch = np.radians([view['yaw'], view['pitch']])
        center = np.array(view['center'], float)
        width, height = view['size']
        scale = view['scale']
        require(center.shape == (3,) and np.isfinite(center).all() and
                all(math.isfinite(x) and x > 0 for x in (width, height, scale)) and
                len(pixel) == 2 and all(0 <= x <= 1 for x in pixel), 'invalid orthographic view')
        right = np.array([np.cos(yaw), np.sin(yaw), 0])
        front = np.array([np.sin(yaw)*np.cos(pitch), -np.cos(yaw)*np.cos(pitch), np.sin(pitch)])
        up = np.cross(front, right)
        pos = (self.xyz-center) @ np.stack([right, up, front]).T
        pos[:, :2] -= [(pixel[0]-.5)*width/scale, (.5-pixel[1])*height/scale]
        tri = pos[self.verts[self.tris]]
        a, b, c = tri.transpose(1, 0, 2)
        def det(p, q):
            return p[:, 0]*q[:, 1] - p[:, 1]*q[:, 0]
        den = det(b-a, c-a)
        weights = np.stack([det(b, c), det(c, a), det(a, b)], axis=1)
        weights /= np.where(abs(den) > 1e-18, den, np.nan)[:, None]
        hits = []
        for i in np.flatnonzero((weights >= -1e-8).all(axis=1)):
            hit = self.face_info(self.tri_faces[i])
            hit.update(depth=float(weights[i] @ tri[i, :, 2]),
                       point=(weights[i] @ self.xyz[self.verts[self.tris[i]]]).tolist(),
                       triangle=int(i), barycentric=weights[i].tolist())
            hits.append(hit)
        return sorted(hits, key=lambda h: -h['depth'])

    def packet(self):
        def encode(a):
            return base64.b64encode(a.tobytes()).decode('ascii')
        return {k: encode(getattr(self, k)) for k in
                ('xyz', 'edges', 'starts', 'verts', 'lines', 'tris', 'faces')} | dict(
                    normals=encode(self.normals.astype('<f4')),
                    bad=sorted(self.bad_faces), winding=sorted(self.bad_winding),
                    seams=np.flatnonzero(self.seams).tolist(), meta=self.describe())

    def validate(self, plan):
        require(plan['schema'] == 'daps.uv-selection.1' and plan['token'] == self.token,
                'stale selection or wrong asset')
        selected = ids(plan['faces'], len(self.normals), 'faces')
        locked = ids(plan['locked'], len(self.normals), 'locked')
        seams = ids(plan['seams'], len(self.edges), 'seams')
        require(selected and not selected & locked, 'empty or locked selection')
        require(not selected & self.bad_faces, 'duplicate or collapsed faces in selection')
        require(isinstance(plan['part'], str) and 0 < len(plan['part'].strip()) <= 120,
                'name this part first')
        use = Counter(int(e) for f in selected for e in self.lines[self.slice(f)])
        conflict = [e for e, count in use.items() if count > 1 and
                    (self.degree[e] != 2 or e in self.bad_winding)]
        require(not conflict, f'layer or winding conflict at edges {conflict[:16]}')
        require(all(use[e] == 2 for e in seams), 'seams must be internal ordinary shared edges')
        return sorted(selected), seams
