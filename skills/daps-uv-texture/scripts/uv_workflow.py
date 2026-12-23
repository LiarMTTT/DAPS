"""Native Blender UV workflow. Run in a new factory background process only."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SHARED = HERE / "_shared"
if not SHARED.is_dir():
    SHARED = HERE.parents[1] / "daps-general-modeling" / "scripts"
sys.path[:0] = [str(HERE), str(SHARED)]

import bpy
import numpy as np
import uv_console as console
from uv_mesh import Mesh, require, column
from uv_console import read, sha, write, open_mesh, extract_patch, unwrap
from uv_paint import review
from uv_materials import bound_images

# Shared geometry code is also used by the manual modeling skill with an optional offline viewer.
console.HTML_PREVIEW = False
SIZES = (256, 512, 1024, 2048, 4096)
METHODS = ("ANGLE_BASED", "CONFORMAL", "MINIMUM_STRETCH")


def frozen(obj):
    mesh = Mesh(obj)
    require(not obj.animation_data and not obj.data.animation_data and obj.instance_type == 'NONE',
            "use a local static mesh without animation or instancing")
    require(np.linalg.det(mesh.matrix[:3, :3]) > 0, "resolve negative or zero scale in a working copy first")
    return mesh


def image_key(obj, index):
    """Group slots that use the very same base texture, not unrelated 0–1 tiles."""
    slot = obj.material_slots[index] if index < len(obj.material_slots) else None
    mat = slot.material if slot else None
    tree = mat.node_tree if mat else None
    fallback = ('slot', index)
    if not tree:
        return fallback
    surfaces = [n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output]
    if len(surfaces) != 1:
        return fallback
    out = surfaces[0].inputs['Surface'].links
    if len(out) != 1 or out[0].from_node.type != 'BSDF_PRINCIPLED':
        return fallback
    edges = out[0].from_node.inputs['Base Color'].links
    if len(edges) != 1 or edges[0].from_node.type != 'TEX_IMAGE':
        return fallback
    image = edges[0].from_node.image
    if not image:
        return fallback
    if image.filepath and not image.packed_file:
        return ('file', str(Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()))
    return ('image', image.name_full)


def group_faces(obj, mesh, by_image):
    groups = {}
    for k in np.unique(mesh.slots).tolist():
        key = image_key(obj, k) if by_image else ('slot', k)
        groups.setdefault(key, []).append(k)
    for slots in groups.values():
        faces = np.flatnonzero(np.isin(mesh.slots, slots)).tolist()
        label = obj.material_slots[slots[0]].name if slots[0] < len(obj.material_slots) else ""
        yield (label or obj.name), slots, faces


def plan(args):
    source = sha(args.source)
    obj = open_mesh(args.source, args.object)
    mesh = frozen(obj)
    layer = args.use_layer
    require(layer is None or layer in mesh.uv, "unknown UV layer, inspect this mesh first")
    atlases = []
    for label, slots, faces in group_faces(obj, mesh, bool(layer)):
        atlas = dict(part=label, faces=faces, size=args.size, padding=args.padding)
        if not layer:
            counts = np.bincount(mesh.lines[np.isin(mesh.faces, faces)], minlength=len(mesh.edges))
            atlas.update(method='ANGLE_BASED', rotate=0,
                         seams=np.flatnonzero(mesh.seams & (counts == 2)).tolist())
        atlases.append(atlas)
    data = dict(schema="daps.uv.plan.1", source_sha256=source, object=obj.name, token=mesh.token,
                mode="reuse" if layer else "unwrap", layer=layer, atlases=atlases)
    write(args.out/'plan.json', data)
    write(args.out/'mesh.json', mesh.describe() | dict(input_sha256=source,
        materials=[dict(index=k, name=s.name) for k,s in enumerate(obj.material_slots)],
        active_render=[u.name for u in obj.data.uv_layers if u.active_render],
        bad_faces=sorted(mesh.bad_faces), winding_edges=sorted(mesh.bad_winding),
        nonmanifold_shared=np.flatnonzero(mesh.degree > 2).tolist()))
    return dict(status='needs_seam_review', source_sha256=source, token=mesh.token,
                mode=data['mode'], object=obj.name, atlases=len(atlases), faces=len(mesh.normals))


def validate_plan(obj, mesh, spec, source_hash):
    require(spec['schema'] == "daps.uv.plan.1" and spec['source_sha256'] == source_hash and
            spec['object'] == obj.name and spec['token'] == mesh.token, 'stale source, object or mesh token')
    mode, layer = spec['mode'], spec['layer']
    require((mode == 'reuse' and layer in mesh.uv) or (mode == 'unwrap' and layer is None),
            'select one explicit UV layer to reuse, or unwrap on a separate copy')
    require(isinstance(spec['atlases'], list) and spec['atlases'], 'no atlas plan')
    require(not mesh.bad_faces and not mesh.bad_winding and not (mesh.degree > 2).any(),
            'repair collapsed/duplicate faces, winding or shared multi-edges first; see mesh.json')
    assigned = np.full(len(mesh.normals), -1, dtype=np.int32)
    selections = []
    for i, item in enumerate(spec['atlases']):
        allowed = {'part','faces','size','padding'}
        if mode == 'unwrap':
            allowed.update(('seams','rotate','method'))
            require(item.get('method','ANGLE_BASED') in METHODS and item.get('rotate',0) in (0,90,180,270),
                    'check unwrap method and rotation')
        require(not set(item)-allowed, f'check atlas {i+1} keys and mode')
        size, pad = item['size'], item['padding']
        require(type(size) is int and size in SIZES and type(pad) is int and 0 <= pad < size/4,
                f'check atlas {i+1} size or padding')
        selection = dict(schema='daps.uv-selection.1', token=mesh.token, part=item['part'],
                         faces=item['faces'], seams=item.get('seams', []), locked=[])
        faces, _ = mesh.validate(selection)
        require(np.all(assigned[faces] == -1), f'face claimed twice in atlas {i+1}')
        assigned[faces] = i
        selections.append(selection)
    missing = np.flatnonzero(assigned < 0)
    require(not len(missing), f'unassigned faces {missing[:16].tolist()}; use trial for a patch')
    if mode == 'reuse':
        for label, _, faces in group_faces(obj, mesh, True):
            require(np.all(assigned[faces] == assigned[faces[0]]),
                    f'check all faces sampling the same image together: {label}')
    return selections


def check_corners(base, local, mapping):
    target = np.concatenate([np.arange(base.starts[i],base.starts[i+1]) for i in mapping['faces']])
    require(np.array_equal(base.verts[target], np.asarray(mapping['vertices'])[local.verts]),
            "changed corner order")
    tri_mask = np.isin(base.tri_faces, mapping['faces'])
    require(np.array_equal(base.tris[tri_mask], target[local.tris]),
            "different loop triangulation, work on a frozen triangulation")
    return target


def layout(args):
    source_hash = sha(args.source)
    spec = read(args.plan)
    obj = open_mesh(args.source, spec['object'])
    base = frozen(obj)
    selections = validate_plan(obj, base, spec, source_hash)
    # Preserve the actual smooth/split normals from the source, not those of an isolated island.
    normals = column(obj.data.corner_normals, 'vector', 3, '<f4').astype(float)
    normals = normals @ np.linalg.inv(base.matrix[:3,:3].astype(float))
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-15)
    cache = {}
    originals = [bound_images(obj,base,sel['faces'],spec['layer'],cache)
                 if spec['mode']=='reuse' else None for sel in selections]
    write(args.out/'plan.json', spec)
    rows = []
    for i, (sel, item) in enumerate(zip(selections, spec['atlases']), 1):
        folder = args.out/f'{i:02d}'
        folder.mkdir()
        # extract_patch resets the background scene. Use the frozen arrays afterwards.
        patch, mapping = extract_patch(base, sel)
        target = check_corners(base, Mesh(patch), mapping)
        if spec['mode'] == 'reuse':
            lname = 'DAPS.Paint'
            u = patch.data.uv_layers.new(name=lname, do_init=False)
            u.uv.foreach_set('vector', np.ascontiguousarray(base.uv[spec['layer']][target]).ravel())
            patch.data.edges.foreach_set('use_seam', base.seams[mapping['edges']].copy())
            patch.data.update()
            require(np.array_equal(Mesh(patch).uv[lname], base.uv[spec['layer']][target]), 'reuse drift')
        else:
            lname = unwrap(patch, item['size'], item['padding'],
                           item.get('method','ANGLE_BASED'), item.get('rotate',0))
        write(folder/'mapping.json', mapping)
        sampled = Mesh(patch)
        loops = check_corners(base, sampled, mapping)[sampled.tris]
        local_uv = sampled.uv[lname][sampled.tris]
        report = review(patch, lname, Namespace(out=folder, size=item['size'], padding=item['padding']), mapping)
        write(folder/'report.json', report)
        ok = report['status'] == 'needs_visual_review'
        if ok:
            face_ids = base.faces[loops[:,0]]
            vertices = base.verts[loops]
            np.savez_compressed(folder/'surface.npz',source_sha256=source_hash, token=base.token,
                uv_sha256=report['uv_sha256'], source_face=face_ids, source_slot=base.slots[face_ids],
                source_loop=loops, source_vertex=vertices, world_position=base.xyz[vertices],
                world_normal=normals[loops].astype('<f4'), uv=local_uv)
        rows.append(dict(id=folder.name, part=item['part'], faces=len(sel['faces']), original=originals[i-1],
                         surface_sha256=sha(folder/'surface.npz') if ok else None,
                         status=report['status'], blocking=report['blocking'],
                         template=sha(folder/'template.json') if ok else None))
        print('Atlas', folder.name, item['part'], report['status'], report['blocking'], flush=True)
    good = all(r['template'] for r in rows)
    require(sha(args.source) == source_hash, 'source changed during layout')
    data = dict(schema='daps.uv.layout.1', source_sha256=source_hash, token=base.token,
                geometry=base.geometry, object=spec['object'], faces=len(base.normals),
                plan_sha256=sha(args.out/'plan.json'), mode=spec['mode'], layer=spec['layer'],
                atlases=rows, status='needs_visual_review' if good else 'blocked')
    write(args.out/'layout.json', data)
    return dict(status=data['status'], atlases=len(rows), faces=len(base.normals),
                layout_sha256=sha(args.out/'layout.json'))


def main():
    require(bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv and
            '--disable-autoexec' in sys.argv, 'use an empty factory background Blender with scripts disabled')
    argv = sys.argv[sys.argv.index('--')+1:]
    actions = ['plan','layout','build','verify']
    if argv and argv[0] in ('prepare','inspect','select','trial','review','canvas','bind','assemble'):
        return console.main()
    parser = ArgumentParser(description=__doc__, epilog='Patch commands: prepare inspect select trial review canvas bind assemble')
    commands = parser.add_subparsers(dest='cmd', required=True)
    for name in actions:
        p = commands.add_parser(name)
        p.add_argument('source', type=Path)
        p.add_argument('out', type=Path)
        if name in ('plan','verify'):
            p.add_argument('--object')
        if name == 'plan':
            p.add_argument('--use-layer', help='reuse the named layer without unwrapping')
            p.add_argument('--size', type=int, choices=SIZES, default=2048)
            p.add_argument('--padding', type=int, default=8)
        elif name == 'layout':
            p.add_argument('--plan', type=Path, required=True)
        elif name == 'build':
            p.add_argument('--layout', type=Path, required=True)
            p.add_argument('--checked', type=Path, required=True)
            p.add_argument('--layer', default='DAPS.Paint')
            p.add_argument('--packed-preview', action='store_true')
        elif name == 'verify':
            p.add_argument('--compare', type=Path, help='report.json from a previous verify of this mesh')
            p.add_argument('--proof', action='store_true')
            p.add_argument('--direction', nargs=3, type=float, default=[0,-1,0])
            p.add_argument('--frame', type=float, nargs=4, metavar=('X','Y','Z','WIDTH'))
            p.add_argument('--pixels', type=int, default=768)
            p.add_argument('--samples', type=int, default=12)
    args = parser.parse_args(argv)
    args.source = args.source.resolve(strict=True)
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    try:
        digest = sha(args.source)
        if args.cmd == 'plan':
            require(0 <= args.padding < args.size/4, 'invalid padding')
            result = plan(args)
        elif args.cmd == 'layout':
            result = layout(args)
        else:
            import model_io
            result = model_io.build(args) if args.cmd == 'build' else model_io.verify(args)
        require(sha(args.source) == digest, 'source blend changed')
        result.update(blender=bpy.app.version_string, input_sha256=digest)
        write(args.out/'report.json', result)
        print('DAPS_RESULT', result['status'], args.out/'report.json')
    except Exception as exc:
        write(args.out/'failed.json', dict(status='failed', reason=str(exc)))
        raise


if __name__ == '__main__':
    sys.modules['uv_workflow'] = sys.modules[__name__]
    main()
