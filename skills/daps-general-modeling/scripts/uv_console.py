"""DAPS UV tools. Use in a fresh background Blender process. See references/uv-console.md."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter
import zipfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
HTML_PREVIEW = (HERE/'uv_desk.html').is_file()
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from uv_mesh import Mesh, require, ids, column


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, obj):
    with path.open('x', encoding='utf8') as fp:
        json.dump(obj, fp, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def build_object(name, xyz, faces, source, edges=()):
    m = bpy.data.meshes.new(name)
    m.from_pydata(xyz, edges, faces)
    m.update()
    obj = bpy.data.objects.new(name, m)
    obj['source_sha256'] = source
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.context.view_layer.update()
    return obj


def clean_import(path, name):
    """Keep only the FBX positions and ordered topology. Never extract archive textures."""
    require(bpy.app.background, 'clean_import is a background-only scene reset')
    require(path.suffix.lower() in ('.zip', '.fbx'), 'expected FBX or one FBX inside ZIP')
    digest = sha(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)/'geometry.fbx'
        if path.suffix.lower() == '.zip':
            with zipfile.ZipFile(path) as archive:
                files = [f for f in archive.infolist() if f.filename.lower().endswith('.fbx')]
                require(len(files) == 1 and files[0].file_size <= 512*1024**2,
                        'select one FBX under 512 MiB')
                target.write_bytes(archive.read(files[0]))
        else:
            target.write_bytes(path.read_bytes())
        fbx_hash = sha(target)
        require(bpy.ops.wm.fbx_import(filepath=str(target), use_anim=False, use_custom_props=False,
                                       use_custom_normals=False) == {'FINISHED'}, 'FBX import failed')
        objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        require(len(objects) == 1, 'isolate one static mesh first')
        obj = objects[0]
        raw = Mesh(obj)
        face_list = [raw.verts[raw.slice(i)].tolist() for i in range(len(raw.normals))]
        record = dict(file=path.name, source_sha256=digest, fbx_sha256=fbx_hash,
                      imported_object=obj.name, discarded_layers=list(raw.uv),
                      discarded_slots=len(obj.material_slots), discarded_images=len(bpy.data.images),
                      imported_matrix=raw.matrix.tolist(), unit_scale=bpy.context.scene.unit_settings.scale_length)
        require(np.linalg.det(raw.matrix[:3, :3]) > 0, 'negative scale or singular transform')
        points, edges = raw.xyz.tolist(), raw.edges.tolist()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        result = build_object(name, points, face_list, digest, edges)
        fresh = Mesh(result)
        for attr in ('xyz', 'verts', 'starts', 'edges', 'lines'):
            require(np.array_equal(getattr(raw, attr), getattr(fresh, attr)), f'import changed {attr}')
        require(not fresh.uv and not result.material_slots and not bpy.data.images and
                not fresh.seams.any(), 'contaminated geometry')
        require(sha(path) == digest, 'source changed during import')
        return result, record


def open_mesh(path, obj_name=None):
    require(bpy.app.background, 'open_mesh is a background-only scene reset')
    require(path.suffix.lower() == '.blend', 'expected saved working .blend')
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False, use_scripts=False)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and
              (obj_name is None or o.name == obj_name)]
    require(len(meshes) == 1, 'specify an unambiguous mesh with --object')
    return meshes[0]


def save_reopen(obj, path):
    require(not path.exists(), 'refuse overwrite')
    name, token = obj.name, Mesh(obj).token
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    require(bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()), compress=True,
                                       relative_remap=True) == {'FINISHED'}, 'save failed')
    result = open_mesh(path, name)
    require(Mesh(result).token == token, 'mesh/UV changed after reopening')
    return result


def viewer(mesh, path, extra=None):
    if not HTML_PREVIEW:
        return
    template = (HERE/'uv_desk.html').read_text(encoding='utf8')
    js = '\n'.join((HERE/name).read_text(encoding='utf8') for name in ('uv_view.js', 'uv_desk.js'))
    template = template.replace('/*DESK_SCRIPT*/', js)
    payload = json.dumps(mesh.packet() | (extra or {}), ensure_ascii=False, allow_nan=False,
                         separators=(',', ':')).replace('<', '\\u003c')
    with path.open('x', encoding='utf8') as fp:
        fp.write(template.replace('/*MESH_PACKET*/null', payload))


def prepare(args):
    obj, origin = clean_import(args.source, args.name)
    path = args.out/'base.blend'
    obj = save_reopen(obj, path)
    snap = Mesh(obj)
    require(not obj.material_slots and not snap.uv and not bpy.data.images, 'unexpected image or UV')
    meta = snap.describe()
    write(args.out/'topology.json', dict(token=snap.token, winding=sorted(snap.bad_winding),
          multiple=np.flatnonzero(snap.degree > 2).tolist(), open=np.flatnonzero(snap.degree == 1).tolist(),
          duplicates=snap.duplicates, collapsed=snap.collapsed))
    viewer(snap, args.out/'index.html')
    return dict(status='geometry_only', **meta, origin=origin, reopened_sha256=sha(path))


def extract_patch(src, plan):
    require(bpy.app.background, 'extract_patch is a background-only scene reset')
    selected, seams = src.validate(plan)
    loops = [src.verts[src.slice(i)].tolist() for i in selected]
    order = sorted({v for face in loops for v in face})
    loc = {v: i for i, v in enumerate(order)}
    local_faces = [[loc[v] for v in face] for face in loops]
    source_edges = {tuple(sorted(src.edges[e])): int(e)
                    for f in selected for e in src.lines[src.slice(f)]}
    # No copy of the source scene, modifiers, UV layers or materials enters the trial.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build_object('UV.Trial', src.xyz[order].tolist(), local_faces, src.source)
    obj['part'] = plan['part']
    obj['base_token'] = src.token
    obj['base_name'] = src.name
    edge_ids = []
    for edge in obj.data.edges:
        key = tuple(sorted(order[i] for i in edge.vertices))
        edge_ids.append(source_edges[key])
        edge.use_seam = edge_ids[-1] in seams
    for name, domain, values in (('base_face', 'FACE', selected), ('base_vertex', 'POINT', order),
                                  ('base_edge', 'EDGE', edge_ids)):
        attr = obj.data.attributes.new(name, 'INT', domain)
        attr.data.foreach_set('value', np.asarray(values, dtype=np.int32))
    return obj, dict(base_token=src.token, base_name=src.name, faces=selected, vertices=order, edges=edge_ids)


def unwrap(obj, size, padding, method, rotation):
    layer = obj.data.uv_layers.new(name='DAPS.Paint', do_init=False)
    obj.data.uv_layers.active = layer
    name = layer.name
    before = Mesh(obj)
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        bpy.ops.mesh.select_all(action='SELECT')
        require(bpy.ops.uv.unwrap(method=method, margin=0.001, correct_aspect=False) == {'FINISHED'},
                'unwrap cancelled')
        bpy.ops.uv.select_all(action='SELECT')
        gap = (padding+1)/size
        require(bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method='FRACTION',
                                        margin=gap, shape_method='CONVEX') == {'FINISHED'},
                'pack cancelled')
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    if rotation:
        uv = Mesh(obj).uv[name] - .5
        for _ in range(rotation//90):
            uv = np.stack((-uv[:, 1], uv[:, 0]), axis=1)
        obj.data.uv_layers[name].uv.foreach_set('vector', (uv+.5).ravel())
        obj.data.update()
    after = Mesh(obj)
    require(after.geometry == before.geometry and np.array_equal(before.seams, after.seams),
            'unwrap changed topology, order, coordinates or seams')
    return name


def trial(args):
    from uv_paint import review
    path = args.source
    old_hash = sha(path)
    src = Mesh(open_mesh(path, args.object))
    plan = read(args.plan)
    obj, mapping = extract_patch(src, plan)
    layer = unwrap(obj, args.size, args.padding, args.method, args.rotate)
    write(args.out/'selection.json', plan)
    write(args.out/'mapping.json', mapping)
    result = review(obj, layer, args, mapping)
    require(sha(path) == old_hash, 'base changed during trial')
    return dict(**result, base_sha256=old_hash, base_token=src.token,
                method=args.method, rotation=args.rotate, part=plan['part'])


def inspect(args):
    mesh = Mesh(open_mesh(args.source, args.object))
    if args.face is not None:
        return mesh.face_info(args.face) | dict(token=mesh.token)
    if args.plan:
        plan = read(args.plan)
        require(mesh.token == plan['token'], 'stale view')
        hits = mesh.probe(plan['view'], plan['pixel'])
        if plan.get('visibleOnly') is not None:
            subset = set(plan['visibleOnly'])
            hits = [h for h in hits if h['face'] in subset]
        return dict(token=mesh.token, hits=hits, same_faces=list(dict.fromkeys(
                    h['face'] for h in hits)) == plan.get('hitFaces'))
    return mesh.describe() | dict(input_sha256=sha(args.source))


def select(args):
    obj = open_mesh(args.source, args.object)
    mesh = Mesh(obj)
    locked = ids(args.lock, len(mesh.normals), 'locked')
    barriers = ids(args.stop, len(mesh.edges), 'barriers')
    if args.capture:
        require(not args.stop and not args.rings, 'capture reads the saved face selection as-is')
        faces = np.flatnonzero(column(obj.data.polygons, 'select', dtype=bool)).tolist()
    else:
        faces = mesh.select(args.seed, args.rings, args.angle, locked, barriers)
    plan = dict(schema='daps.uv-selection.1', token=mesh.token, part=args.part, faces=faces,
                locked=sorted(locked), seams=args.seam)
    mesh.validate(plan)
    write(args.out/'selection.json', plan)
    return dict(status='needs_visual_review', token=mesh.token, count=len(faces), seed=args.seed,
                selection_sha256=sha(args.out/'selection.json'), captured=args.capture)


def main():
    require(bpy.app.background and '--factory-startup' in sys.argv and '--disable-autoexec' in sys.argv,
            'run only in fresh background Blender with --factory-startup --disable-autoexec')
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest='cmd', required=True)
    for cmd in ('prepare', 'inspect', 'select', 'trial', 'review', 'canvas', 'bind', 'assemble'):
        q = commands.add_parser(cmd)
        q.add_argument('source', type=Path)
        if cmd != 'inspect':
            q.add_argument('out', type=Path)
        if cmd == 'prepare':
            q.add_argument('--name', required=True)
        else:
            q.add_argument('--object')
        if cmd == 'inspect':
            q.add_argument('--face', type=int)
            q.add_argument('--plan', type=Path)
        if cmd == 'select':
            mode = q.add_mutually_exclusive_group(required=True)
            mode.add_argument('--seed', type=int)
            mode.add_argument('--capture', action='store_true')
            q.add_argument('--part', required=True)
            q.add_argument('--rings', type=int, default=0)
            q.add_argument('--angle', type=float, default=55)
            for option in ('--lock', '--stop', '--seam'):
                q.add_argument(option, type=int, action='append', default=[])
        if cmd == 'trial':
            q.add_argument('--plan', type=Path, required=True)
            q.add_argument('--method', choices=['ANGLE_BASED', 'CONFORMAL', 'MINIMUM_STRETCH'],
                           default='ANGLE_BASED')
            q.add_argument('--rotate', type=int, choices=[0, 90, 180, 270], default=0)
        if cmd in ('trial', 'review'):
            q.add_argument('--size', type=int, choices=[256, 512, 1024, 2048, 4096], default=1024)
            q.add_argument('--padding', type=int, default=8)
        if cmd == 'review':
            q.add_argument('--layer', required=True)
        if cmd == 'assemble':
            q.add_argument('--patch', type=Path, action='append', required=True)
        if cmd == 'bind':
            q.add_argument('--paint', required=True, type=Path)
        if cmd in ('bind', 'canvas'):
            q.add_argument('--manifest', required=True, type=Path)
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    start = perf_counter()
    if args.cmd == 'inspect':
        print('DAPS_RESULT', json.dumps(inspect(args), ensure_ascii=False))
        return
    if hasattr(args, 'padding'):
        require(0 <= args.padding < args.size/4, 'invalid pixel padding')
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    try:
        if args.cmd == 'prepare':
            result = prepare(args)
        elif args.cmd == 'select':
            result = select(args)
        elif args.cmd == 'trial':
            result = trial(args)
        elif args.cmd == 'assemble':
            from uv_assemble import assemble
            result = assemble(args)
        else:
            from uv_paint import bind, review
            obj = open_mesh(args.source, args.object)
            result = review(obj, args.layer, args) if args.cmd == 'review' else bind(obj, args)
        result.update(blender=bpy.app.version_string, seconds=round(perf_counter()-start, 3))
        write(args.out/'report.json', result)
        print('DAPS_RESULT', json.dumps(result, ensure_ascii=False))
    except Exception as exc:
        write(args.out/'failed.json', dict(status='failed', reason=str(exc), source=str(args.source)))
        raise


if __name__ == '__main__':
    # Keep companion scripts on the same module instance when running via --python.
    sys.modules['uv_console'] = sys.modules[__name__]
    main()
