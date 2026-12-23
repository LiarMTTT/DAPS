"""Return one or more disjoint UV patches to an independent full-context copy."""
import base64
import shutil

import numpy as np
import bpy

from uv_mesh import Mesh, column, ids, require
from uv_console import open_mesh, read, save_reopen, sha, viewer, write
from uv_audit import audit
from uv_paint import plug, verify_material


def load_patch(folder, base):
    report = read(folder/'report.json')
    require(report['status'] == 'needs_visual_review', 'blocked or incomplete patch')
    painted = 'paint_blend_sha256' in report
    if painted:
        project, image = folder/'paint.blend', folder/'basecolor.png'
        expected, mapping_id = report['paint_blend_sha256'], report['mapping_sha256']
    else:
        project, image = folder/'candidate.blend', folder/'direction.png'
        template = read(folder/'template.json')
        expected, mapping_id = template['candidate_sha256'], template['mapping_sha256']
    require(sha(project) == expected and sha(image) == report['reopened']['sha256'],
            'patch or image changed, run review again')
    require(mapping_id and mapping_id == sha(folder/'mapping.json'), 'missing or changed base mapping')
    mapping = read(folder/'mapping.json')
    require(mapping['base_token'] == base.token, 'different base or stale patch')
    obj = open_mesh(project)
    mesh = Mesh(obj)
    require(mesh.token == report['token'] and obj.get('base_token') == base.token and
            mesh.source == base.source, 'different source')
    layer = report['layer']
    verify_material(obj, image, report['size'], layer)
    check = audit(mesh, layer, report['size'], report['padding'])
    require(check['status'] == 'needs_visual_review' and check['uv_sha256'] == report['uv_sha256'],
            'failed UV recheck')
    for key, attr, count in [('faces', 'base_face', len(base.normals)),
                             ('edges', 'base_edge', len(base.edges)),
                             ('vertices', 'base_vertex', len(base.xyz))]:
        ids(mapping[key], count, key)
        values = column(obj.data.attributes[attr].data, 'value')
        require(values.tolist() == mapping[key], f'{attr} mapping drift')
    order = np.array(mapping['vertices'])
    require(np.array_equal(base.xyz[order], mesh.xyz), 'edited vertex positions, reselect on base')
    target = np.concatenate([np.arange(base.starts[f], base.starts[f+1]) for f in mapping['faces']])
    require(np.array_equal(np.diff(base.starts)[mapping['faces']], np.diff(mesh.starts)) and
            np.array_equal(base.verts[target], order[mesh.verts]) and
            np.array_equal(base.lines[target], np.array(mapping['edges'])[mesh.lines]),
            'changed face, corner or edge order')
    return dict(faces=mapping['faces'], loops=target, uv=mesh.uv[layer],
                cuts=[mapping['edges'][e] for e in check['cross_island']+check['inner_slits']],
                marked=[mapping['edges'][e] for e in check['marked']], size=report['size'],
                image=image, part=obj.get('part', obj.name), painted=painted,
                project_sha256=expected, uv_sha256=check['uv_sha256'])


def assemble(args):
    base_hash = sha(args.source)
    obj = open_mesh(args.source, args.object)
    base = Mesh(obj)
    require(not base.uv and not obj.material_slots and not base.seams.any() and obj.data.users == 1 and
            len([o for o in bpy.context.scene.objects if o.type == 'MESH']) == 1,
            'use the clean base from prepare')
    parts = [load_patch(folder, base) for folder in args.patch]
    obj = open_mesh(args.source, args.object)
    require(Mesh(obj).token == base.token, 'base changed')
    slots = np.zeros(len(base.normals), dtype=np.int32)
    uv = np.zeros((len(base.verts), 2), dtype='<f4')
    marks = np.zeros(len(base.edges), dtype=bool)
    layer = obj.data.uv_layers.new(name='DAPS.Context', do_init=False).name
    obj.data.materials.append(bpy.data.materials.new('Unassigned'))
    entries = []
    payload = []
    for slot, patch in enumerate(parts, 1):
        fs = patch['faces']
        require(not slots[fs].any(), 'patches claim the same base face')
        slots[fs] = slot
        uv[patch['loops']] = patch['uv']
        marks[patch['marked']] = True
        target = args.out/f'atlas-{slot:02}.png'
        shutil.copyfile(patch['image'], target)
        plug(obj, target, layer, append=True)
        entries.append({k: patch[k] for k in ('part', 'faces', 'size', 'painted', 'uv_sha256',
                                               'project_sha256', 'cuts', 'marked')} |
                       dict(slot=slot, image=target.name))
        payload.append(dict(name=patch['part'], painted=patch['painted'],
                            png=base64.b64encode(target.read_bytes()).decode('ascii')))
    boundaries, incomplete, multi = [], [], []
    for e, loops in enumerate(base.links):
        assigned = {int(slots[base.faces[i]]) for i in loops}
        if len(assigned) > 1:
            if len(loops) > 2:
                multi.append(e)
            elif 0 in assigned:
                incomplete.append(e)
            else:
                boundaries.append(e)
    marks[boundaries+incomplete] = True
    obj.data.polygons.foreach_set('material_index', slots)
    obj.data.edges.foreach_set('use_seam', marks)
    obj.data.uv_layers[layer].uv.foreach_set('vector', uv.ravel())
    obj.data.update()
    path = args.out/'context.blend'
    obj = save_reopen(obj, path)
    final = Mesh(obj)
    require(base.geometry == final.geometry and np.array_equal(final.slots, slots) and
            np.array_equal(final.seams, marks) and np.array_equal(final.uv[layer], uv),
            'context mapping drift after reopen')
    for item in entries:
        item['reopened'] = verify_material(obj, args.out/item['image'], item['size'], layer, item['slot'])
    write(args.out/'atlases.json', dict(parts=entries, cross_atlas=boundaries,
          unassigned_boundary=incomplete, multi_boundary=multi))
    viewer(final, args.out/'index.html', dict(baseToken=base.token, uv=base64.b64encode(uv.tobytes()).decode('ascii'),
           atlases=payload, slots=base64.b64encode(slots.tobytes()).decode('ascii'),
           part='整模对照 · 灰色为未分配面', qa=f'已回贴 {int((slots > 0).sum())} / {len(slots)} 面'))
    require(sha(args.source) == base_hash, 'source file changed')
    return dict(status='needs_visual_review', source_sha256=base.source, base_sha256=base_hash,
                base_token=base.token, context_sha256=sha(path), token=final.token,
                mapped=int((slots > 0).sum()), unassigned=int((slots == 0).sum()),
                atlases=len(parts), cross_atlas=len(boundaries), unassigned_boundary=len(incomplete),
                multi_boundary=len(multi), layer=layer)
