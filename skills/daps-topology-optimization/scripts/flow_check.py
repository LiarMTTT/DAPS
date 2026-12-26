"""Read-only check for regional quad flow and declared joins on two saved Blender cages."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from collections import defaultdict
import numpy as np

METRICS = {'faces', 'density', 'edge_p95', 'angle_rate', 'jump_rate', 'jump_p95', 'pole_rate'}


def digest(path):
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            h.update(chunk)
        return h.hexdigest()


def parse_spec(data):
    if not isinstance(data, dict) or set(data) - {'regions', 'joins'}:
        raise ValueError('expected regions and/or joins')
    seen = set()
    for field in ('regions', 'joins'):
        rows = data.get(field, [])
        if not isinstance(rows, list):
            raise ValueError(field + ' must be a list')
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError('expected named records')
            name = row.get('name')
            if not isinstance(name, str) or not name.strip() or name in seen or name.startswith('all/'):
                raise ValueError('expected distinct region/chain names')
            seen.add(name)
            if field == 'joins':
                ids = row.get('chain')
                if (set(row) - {'name', 'chain', 'closed'} or type(row.get('closed')) is not bool or
                        not isinstance(ids, list) or len(ids) < 2 + int(row['closed']) or
                        any(type(v) is not int or v < 0 for v in ids) or len(set(ids)) != len(ids)):
                    raise ValueError('expected a simple candidate index chain and explicit closed flag')
                continue
            if set(row) - {'name', 'min', 'max', 'layer', 'improve', 'guard'}:
                raise ValueError('unknown region option')
            for key in ('min', 'max'):
                v = row.get(key)
                if (not isinstance(v, list) or len(v) != 3 or
                        any(type(x) not in (float, int) or not math.isfinite(x) for x in v)):
                    raise ValueError('expected finite 3D world bounds')
            if any(a >= b for a, b in zip(row['min'], row['max'])):
                raise ValueError('empty region')
            if not isinstance(row.get('layer', 'exterior'), str):
                raise ValueError('invalid layer')
            for key in ('guard', 'improve'):
                goals = row.get(key, [])
                if not isinstance(goals, list) or any(g not in METRICS for g in goals):
                    raise ValueError('unknown goal')
    return data


def norm(x):
    return np.linalg.norm(x, axis=-1)


def snapshot(path, name, saved, inner):
    import bpy
    if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False):
        raise ValueError('could not open file')
    return scene_cage(name, saved, inner)


def scene_cage(name, saved, inner):
    """Shared with mesh assessment to measure a single loaded cage before work begins."""
    import bpy
    scene = bpy.context.scene
    obj = scene.objects.get(name)
    if not obj or obj.type != 'MESH' or obj.mode != 'OBJECT':
        raise ValueError('expected mesh in object mode')
    current = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = current.data if saved else obj.data
    if any(m.type == 'MIRROR' and m.show_viewport for m in obj.modifiers):
        raise ValueError('expand mirrors on measurement copies first')
    if saved and (len(mesh.vertices) != len(obj.data.vertices) or len(mesh.polygons) != len(obj.data.polygons)
                  or any(tuple(f.vertices) != tuple(g.vertices) for f, g in zip(mesh.polygons, obj.data.polygons))):
        raise ValueError('saved shape changes connectivity; use matched control cages')
    xform = current.matrix_world.copy()
    world = np.array([tuple(xform @ v.co) for v in mesh.vertices], dtype=float)
    slots = [m.name for m in obj.material_slots]
    labels = [slots[f.material_index] if f.material_index < len(slots) else '' for f in mesh.polygons]
    if set(inner) - set(labels):
        raise ValueError('missing inner layer')
    layers = ['inner/' + m if m in inner else 'exterior' for m in labels]
    cage = Cage(world, [tuple(f.vertices) for f in mesh.polygons], layers)
    info = dict(object=name, frame=scene.frame_current, units=scene.unit_settings.system,
                scale_length=scene.unit_settings.scale_length,
                modifiers=[m.name for m in obj.modifiers if m.show_viewport])
    return cage, info


class Cage:
    def __init__(self, points, faces, layers):
        self.p = np.asarray(points, float)
        if not len(faces) or self.p.shape[1:] != (3,) or not np.isfinite(self.p).all():
            raise ValueError('invalid cage')
        self.layers = np.array(layers)
        self.f = faces
        self.edges = defaultdict(list)
        self.faces_at = defaultdict(set)
        self.neighbors = defaultdict(set)
        center, area, shape, angle, self.keys = [], [], [], [], []
        for i, face in enumerate(faces):
            if len(set(face)) != len(face) or len(face) < 3:
                raise ValueError('invalid face')
            ids = list(face)
            q = self.p[ids]
            center.append(q.mean(0))
            self.keys.append(tuple(sorted(map(tuple, q))))
            for a, b in zip(ids, ids[1:] + ids[:1]):
                self.edges[min(a,b), max(a,b)].append((i, a < b))
                self.faces_at[a].add(i)
                self.neighbors[a].add(b)
                self.neighbors[b].add(a)
            # Average both triangulations of a quad. Other polygons use a center fan.
            edge = np.roll(q, -1, axis=0) - q
            lengths = norm(edge)
            if np.min(lengths) <= 0:
                raise ValueError('zero-length edge at face ' + str(i))
            u = edge / lengths[:, None]
            turn = np.degrees(np.arccos(np.clip((u * np.roll(u, 1, axis=0)).sum(1), -1, 1)))
            angle.append(float(np.max(abs(turn - 90))))
            shape.append(float(np.max(lengths) / np.min(lengths)))
            if len(ids) == 4:
                area.append(norm(np.cross(edge, np.roll(edge, 1, axis=0))).sum() / 4)
            else:
                area.append(norm(np.cross(edge, q - center[-1])).sum() / 2)
        self.center = np.array(center)
        self.area = np.asarray(area)
        if not np.isfinite(self.area).all() or np.min(self.area) <= 0:
            raise ValueError('invalid face areas; check defects first')
        self.ratio = np.asarray(shape)
        self.dev = np.asarray(angle)
        self.quad = np.array([len(f) == 4 for f in faces])
        self.val = np.array([len(self.neighbors[v]) for v in range(len(self.p))])
        self.inside = self.val > 0
        for (a, b), faces_at in self.edges.items():
            if len(faces_at) != 2 or self.layers[faces_at[0][0]] != self.layers[faces_at[1][0]]:
                self.inside[[a,b]] = False
        self.adj = np.array([[x[0][0], x[1][0]] for x in self.edges.values() if len(x) == 2], int).reshape(-1, 2)
        sizes = self.area[self.adj]
        self.jump = sizes.max(1) / sizes.min(1)

    def stats(self, layer, angle, jump, box=None):
        f = self.layers == layer
        # Keep the valence of the whole cage. A measurement cut must not create poles.
        v = np.zeros(len(self.p), bool)
        for i in np.flatnonzero(f):
            v[list(self.f[i])] = True
        v &= self.inside
        if box:
            def inside(q):
                return ((q >= box['min']) & (q < box['max'])).all(1)
            f &= inside(self.center)
            v &= inside(self.p)
        both = f[self.adj].all(1)
        quads = f & self.quad
        skew = quads & (self.dev > angle)
        poles = v & (self.val != 4)
        step = both & (self.jump >= jump)
        def pct(arr):
            return float(np.percentile(arr, 95)) if len(arr) else None
        def rate(mask, total):
            return int(mask.sum()) / int(total.sum()) if total.any() else None
        def top(mask, val):
            idx = np.flatnonzero(mask)
            return idx[np.argsort(-val[idx], kind='stable')[:8]]
        loc = dict(skew_faces=top(skew, self.dev).tolist(), long_faces=top(quads, self.ratio).tolist(),
                   jump_faces=self.adj[top(step, self.jump)].tolist(), poles=np.flatnonzero(poles)[:8].tolist())
        stats = dict(faces=int(f.sum()), quads=int(quads.sum()), surface_area=float(self.area[f].sum()),
                     density=int(f.sum())/float(self.area[f].sum()) if f.any() else None,
                     edge_p95=pct(self.ratio[quads]), angle_rate=rate(skew, quads), angle_faces=int(skew.sum()),
                     pairs=int(both.sum()), jump_p95=pct(self.jump[both]), jump_rate=rate(step, both),
                     jumps=int(step.sum()), interior_vertices=int(v.sum()), poles=int(poles.sum()),
                     pole_rate=rate(poles, v), locations=loc)
        return stats, {self.keys[i] for i in np.flatnonzero(skew)}

    def join(self, spec, tolerance):
        chain = spec['chain']
        if max(chain) >= len(self.p):
            raise ValueError('candidate join index out of bounds')
        problems, ratios, nearby, turns = [], [], [], []
        next_ids = chain[1:] + (chain[:1] if spec['closed'] else [])
        for a, b in zip(chain, next_ids):
            sides = self.edges.get((min(a,b), max(a,b)), [])
            if len(sides) != 2 or sides[0][1] == sides[1][1]:
                problems.append(['missing_or_inconsistent_edge', a, b])
                continue
            i, j = (side[0] for side in sides)
            if self.layers[i] != self.layers[j]:
                problems.append(['check_layer_transition', a, b])
            ratios.append(float(max(self.area[i], self.area[j])/min(self.area[i], self.area[j])))
        for index, i in enumerate(chain):
            # Regular points have a unique pair of edges continuing across the join.
            if spec['closed'] or 0 < index < len(chain)-1:
                across = sorted(self.neighbors[i] - {chain[index-1], chain[(index+1) % len(chain)]})
                if len(across) == 2 and self.val[i] == 4:
                    vectors = self.p[across] - self.p[i]
                    lengths = norm(vectors)
                    directions = vectors / lengths[:,None]
                    deviation = math.degrees(math.acos(float(np.clip(-directions[0] @ directions[1], -1, 1))))
                    turns.append(dict(vertex=i, continuation=across, turn_deg=deviation,
                                      spacing_ratio=float(max(lengths)/min(lengths))))
            # A bow-tie vertex can have two incident faces per edge and still be split.
            links = defaultdict(set)
            ends = 0
            for j in self.neighbors[i]:
                sides = self.edges[min(i,j), max(i,j)]
                if len(sides) == 2:
                    u, w = sides[0][0], sides[1][0]
                    links[u].add(w)
                    links[w].add(u)
                elif len(sides) == 1:
                    ends += 1
                else:
                    problems.append(['nonmanifold_edge', i, j])
            todo = set(self.faces_at[i])
            stack = [todo.pop()] if todo else []
            while stack:
                for n in links[stack.pop()]:
                    if n in todo:
                        todo.remove(n)
                        stack.append(n)
            end_ok = not spec['closed'] and i in (chain[0],chain[-1]) and ends == 2
            if todo or (ends and not end_ok):
                problems.append(['disconnected_fan_or_boundary', i])
            ids = np.flatnonzero(norm(self.p - self.p[i]) <= tolerance)
            nearby.extend([i,int(k)] for k in ids if k != i)
        return dict(name=spec['name'], segments=len(next_ids), issues=problems, coincident_candidates=nearby[:20],
                    adjacent_area_ratios=ratios, valence=[int(self.val[i]) for i in chain], cross_edges=turns)


def compare(first, second, spec, *, angle=45., jump=2., tolerance=1.e-7):
    parse_spec(spec)
    if not (0 < angle < 90 and 1 < jump < math.inf and 0 <= tolerance < math.inf):
        raise ValueError('invalid diagnostic limits')
    rows, blocks = [], []
    layers = sorted(set(first.layers.tolist()) | set(second.layers.tolist()))
    work = [dict(layer=k) for k in layers] + spec.get('regions', [])
    for box in work:
        layer = box.get('layer', 'exterior')
        if layer not in layers:
            raise ValueError('unknown layer ' + layer)
        region = box if 'name' in box else None
        label = box.get('name', 'all/' + layer)
        a, old = first.stats(layer, angle, jump, region)
        b, new = second.stats(layer, angle, jump, region)
        flags = [k for k in sorted(METRICS - {'density','faces'})
                 if None not in (a[k],b[k]) and b[k] > a[k] and not math.isclose(a[k],b[k],rel_tol=1.e-6)]
        if not a['faces'] or not b['faces']:
            blocks.append(label + ':missing_faces')
        for mode in ('improve', 'guard'):
            for key in box.get(mode, []):
                x, y = a[key], b[key]
                if x is None or y is None:
                    blocks.append(label + ':unmeasured:' + key)
                elif ((mode == 'improve' and (y >= x or math.isclose(y,x,rel_tol=1.e-6))) or
                      (mode == 'guard' and y > x and not math.isclose(y,x,rel_tol=1.e-6))):
                    blocks.append(':'.join([label,mode,key]))
        rows.append(dict(name=label, layer=layer, source=a, candidate=b,
                         same_skew_corner_sets=len(old & new), increased=flags))
    joins = [second.join(chain, tolerance) for chain in spec.get('joins', [])]
    for item in joins:
        if item['issues']:
            blocks.append(item['name'] + ':join_requires_repair_or_remap')
    return dict(regions=rows, joins=joins, blockers=blocks,
                status='blocked' if blocks else 'needs_review',
                limits=dict(angle_deviation=angle, area_ratio=jump, near_vertex=tolerance),
                unverified=['semantic_flow', 'undeclared_joins', 'intent_of_density', 'motion', 'detail', 'UV'],
                writes_mesh=False, signoff=None)


def main():
    import bpy
    flags = sys.argv[:sys.argv.index('--')]
    if not (bpy.app.background and not bpy.data.filepath and '--factory-startup' in flags
            and '--disable-autoexec' in flags and not bpy.context.preferences.filepaths.use_scripts_auto_execute):
        raise ValueError('start fresh background Blender with factory defaults and auto-execution disabled')
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('source', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--object', required=True)
    parser.add_argument('--base-object')
    parser.add_argument('--inner-material', action='append', default=[])
    parser.add_argument('--saved-shape', action='store_true')
    parser.add_argument('--spec', type=Path)
    parser.add_argument('--angle-deviation', type=float, default=45.)
    parser.add_argument('--area-ratio', type=float, default=2.)
    parser.add_argument('--near-vertex', type=float, default=1.e-7)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    paths = [p.resolve(strict=True) for p in (args.source, args.candidate)]
    names = [args.object, args.base_object or args.object]
    if args.report.suffix.lower() != '.json' or args.report.exists():
        parser.error('choose a new JSON report path')
    if any(p.suffix.lower() != '.blend' or not p.is_file() for p in paths):
        parser.error('expected two saved Blender inputs')
    if paths[0].samefile(paths[1]) and names[0] == names[1]:
        parser.error('expected distinct objects or files')
    if '' in args.inner_material or len(set(args.inner_material)) != len(args.inner_material):
        parser.error('expected distinct nonempty inner material names')
    def distinct(items):
        if len(dict(items)) != len(items):
            raise ValueError('duplicate spec field')
        return dict(items)
    spec = parse_spec(json.loads(args.spec.read_text('utf-8-sig'), object_pairs_hook=distinct)) if args.spec else {}
    hashes = list(map(digest, paths))
    (a, hi), (b, lo) = [snapshot(p,n,args.saved_shape,args.inner_material) for p,n in zip(paths,names)]
    if any(hi[k] != lo[k] for k in ('units','scale_length','frame')):
        parser.error('match units, scale and frame')
    result = compare(a,b,spec,angle=args.angle_deviation,jump=args.area_ratio,tolerance=args.near_vertex)
    if hashes != list(map(digest, paths)):
        raise ValueError('input changed during measurement')
    result.update(schema='daps.topology.flow.1', high=dict(hi,sha256=hashes[0]), base=dict(lo,sha256=hashes[1]),
                  saved_shape=args.saved_shape, spec=spec)
    with args.report.open('x',encoding='utf8') as stream:
        json.dump(result, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
