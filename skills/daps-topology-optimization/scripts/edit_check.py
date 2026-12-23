"""Read-only authored mesh snapshots. Import capture/compare in Blender, or run the isolated CLI."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys


@dataclass(frozen=True)
class Snapshot:
    name: str
    xyz: tuple
    faces: tuple
    edges: tuple
    ids: tuple | None = None
    dependencies: tuple = ()
    domain: str = 'mesh'
    id_attribute: str | None = None


def capture(obj, id_attribute=None):
    """Read current authored elements, including uncommitted edit-mode data. Never flush or switch modes."""
    if obj.type != 'MESH' or obj.is_evaluated or obj.data.is_evaluated:
        raise ValueError('expected an original mesh object')
    mesh = obj.data
    deps = tuple(tag + ':' + item.name for tag, items in (
        ('uv', mesh.uv_layers), ('key', mesh.shape_keys.key_blocks if mesh.shape_keys else ()),
        ('group', obj.vertex_groups), ('modifier', obj.modifiers), ('material', obj.material_slots)
    ) for item in items)
    if mesh.is_editmode:
        import bmesh
        bm = bmesh.from_edit_mesh(mesh)
        vertices = list(bm.verts)
        local = {v: i for i, v in enumerate(vertices)}
        faces = tuple(tuple(local[v] for v in f.verts) for f in bm.faces)
        edges = tuple(tuple(local[v] for v in e.verts) for e in bm.edges)
        layer = bm.verts.layers.int.get(id_attribute) if id_attribute else None
        ids = tuple(v[layer] for v in vertices) if layer is not None else None
        domain = 'edit_iteration'
    else:
        vertices = mesh.vertices
        faces = tuple(tuple(f.vertices) for f in mesh.polygons)
        edges = tuple(tuple(e.vertices) for e in mesh.edges)
        attr = mesh.attributes.get(id_attribute) if id_attribute else None
        ids = (tuple(row.value for row in attr.data)
               if attr and attr.domain == 'POINT' and attr.data_type == 'INT' else None)
        domain = 'mesh'
    if id_attribute and ids is None:
        raise ValueError('missing integer point attribute: ' + id_attribute)
    return Snapshot(obj.name, tuple(tuple(v.co) for v in vertices), faces, edges,
                    ids, deps, domain, id_attribute)


def sample(values):
    return {'count': len(values), 'first': list(values[:16])}


def ring(face):
    start = face.index(min(face))
    return face[start:] + face[:start]


def inspect(s):
    n = len(s.xyz)
    if not n or not s.faces:
        raise ValueError('an empty mesh cannot establish an edit comparison')
    if any(len(v) != 3 or not all(isfinite(x) for x in v) for v in s.xyz):
        raise ValueError('expected finite XYZ coordinates')
    if s.ids is not None and (len(s.ids) != n or len(set(s.ids)) != n or
                              not all(type(i) is int for i in s.ids)):
        raise ValueError('expected unique integer IDs for every vertex')
    errors, review, sides = defaultdict(list), defaultdict(list), defaultdict(list)
    edge_ids, known = {}, {}
    for i, edge in enumerate(s.edges):
        if len(edge) != 2 or min(edge) < 0 or max(edge) >= n:
            raise ValueError('bad vertex reference on edge %d' % i)
        a, b = edge
        key = tuple(sorted(edge))
        if s.xyz[a] == s.xyz[b]:
            errors['zero_length_edges'].append(i)
        if key in edge_ids:
            errors['duplicate_edges'].append(i)
        edge_ids[key] = i
    for i, face in enumerate(s.faces):
        if len(face) < 3 or len(set(face)) < len(face) or min(face) < 0 or max(face) >= n:
            raise ValueError('invalid face loop at face %d' % i)
        key = min(ring(face), ring(face[::-1]))
        if key in known:
            errors['duplicate_faces'].append([known[key], i])
        known[key] = i
        # Collinear and collapsed loops are defects. A cancelling area vector alone
        # cannot distinguish a crossed polygon from a folded non-planar face.
        normal = [0.0, 0.0, 0.0]
        noncollinear = False
        for a, b in zip(face, face[1:] + face[:1]):
            pair = (min(a, b), max(a, b))
            if pair not in edge_ids:
                raise ValueError('missing edge for face %d' % i)
            sides[pair].append(a)
            x, y, z = s.xyz[a]
            u, v, w = s.xyz[b]
            ox, oy, oz = s.xyz[face[0]]
            x, y, z, u, v, w = x-ox, y-oy, z-oz, u-ox, v-oy, w-oz
            cross = (y*w-z*v, z*u-x*w, x*v-y*u)
            noncollinear |= any(cross)
            for k in range(3):
                normal[k] += cross[k]
        if not noncollinear:
            errors['collapsed_faces'].append(i)
        elif not any(normal):
            review['cancelling_area_faces'].append(i)
    boundary = []
    for edge, i in edge_ids.items():
        uses = sides.get(edge, ())
        if not uses:
            review['wire_edges'].append(i)
        elif len(uses) == 1:
            boundary.append(i)
        elif len(uses) > 2:
            errors['multi_face_edges'].append(i)
        elif uses[0] == uses[1]:
            errors['winding_conflicts'].append(i)
    tris = [i for i, f in enumerate(s.faces) if len(f) == 3]
    ngons = [i for i, f in enumerate(s.faces) if len(f) > 4]
    return dict(vertices=n, edges=len(s.edges), faces=len(s.faces), numbering=s.domain,
                triangles=sample(tris), quads=len(s.faces)-len(tris)-len(ngons), ngons=sample(ngons),
                boundary_edges=sample(boundary), dependencies=s.dependencies,
                errors={k: sample(v) for k, v in errors.items()},
                review={k: sample(v) for k, v in review.items()})


def triangle_delta(before, after):
    """Compare authored triangular footprints. Never infer identity from matching local indices."""
    def tris(mesh, keys):
        return {i: tuple(sorted(keys[v] for v in face))
                for i, face in enumerate(mesh.faces) if len(face) == 3}
    if before.id_attribute != after.id_attribute or (before.ids is None) != (after.ids is None):
        raise ValueError('incompatible vertex ID sources')
    if before.ids is not None:
        left, right, basis = before.ids, after.ids, 'persistent_ids'
    else:
        left, right, basis = before.xyz, after.xyz, 'unresolved'
        a, b = set(left), set(right)
        if len(a) == len(left) and len(b) == len(right) and (a <= b or b <= a):
            # Includes extrusion and dissolve when every retained position is stable.
            basis = 'unchanged_unique_positions'
    old, new = tris(before, left), tris(after, right)
    if not old or not new:
        return dict(basis='one_side_empty', added_faces=sample(list(new)), retained=0,
                    removed_faces=sample(list(old)), minimum_added=len(new))
    if basis == 'unresolved' or len(set(new.values())) != len(new) or len(set(old.values())) != len(old):
        return dict(basis='unresolved', added_faces=None, retained=None, removed_faces=None,
                    minimum_added=max(0, len(new)-len(old)))
    prev, curr = set(old.values()), set(new.values())
    added = [i for i, f in new.items() if f not in prev]
    removed = [i for i, f in old.items() if f not in curr]
    return dict(basis=basis, added_faces=sample(added), retained=len(prev & curr),
                removed_faces=sample(removed), minimum_added=len(added))


def compare(before, after, role='authoring'):
    if before.name != after.name:
        raise ValueError('compare snapshots of the same object')
    if role not in ('authoring', 'game-source', 'export-copy'):
        raise ValueError('unknown target role')
    old, new = inspect(before), inspect(after)
    delta = triangle_delta(before, after)
    if role != 'authoring':
        policy = 'separate_export_review' if role == 'export-copy' else 'review_engine_budget'
    elif delta['minimum_added']:
        policy = 'use_quads_or_document_exception'
    elif delta['basis'] == 'unresolved':
        policy = 'check_correspondence'
    else:
        policy = 'no_added_triangles'
    removed = sorted((Counter(before.dependencies) - Counter(after.dependencies)).elements())
    return dict(schema='daps.topology.edit.1', object=before.name, role=role,
                before=old, after=new, triangles=delta, triangle_policy=policy,
                missing_dependencies=removed,
                status='inspect_before_continuing' if new['errors'] or removed else 'needs_review',
                writes_mesh=False, signoff=None)


def digest(path):
    h = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    import bpy
    if not (bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv):
        raise ValueError('use a new isolated Blender background process')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('before', type=Path)
    p.add_argument('after', type=Path)
    p.add_argument('--object', required=True)
    p.add_argument('--role', choices=('authoring', 'game-source', 'export-copy'), default='authoring')
    p.add_argument('--id-attribute')
    p.add_argument('--report', type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    files = [f.resolve(strict=True) for f in (args.before, args.after)]
    if any(f.suffix.lower() != '.blend' or not f.is_file() for f in files):
        raise ValueError('expected two saved .blend files')
    hashes = [digest(f) for f in files]
    snapshots = []
    for f in files:
        if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=False, use_scripts=False):
            raise ValueError('could not open input')
        objects = [o for o in bpy.context.scene.objects if o.name == args.object]
        if len(objects) != 1:
            raise ValueError('object absent or ambiguous: ' + args.object)
        snapshots.append(capture(objects[0], args.id_attribute))
    report = compare(*snapshots, role=args.role)
    if hashes != [digest(f) for f in files]:
        raise ValueError('input changed during comparison')
    report.update(before_sha256=hashes[0], after_sha256=hashes[1], id_attribute=args.id_attribute)
    body = json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
    if args.report:
        with args.report.open('x', encoding='utf8') as f:
            f.write(body + '\n')
    else:
        print(body)


if __name__ == '__main__':
    main()
