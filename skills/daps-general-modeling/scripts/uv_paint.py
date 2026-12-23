"""Diagnostic raster maps, trial material and guarded sRGB return path."""
import base64
from pathlib import Path
import shutil
import struct
import zlib

import bpy
import numpy as np

from uv_mesh import Mesh, require, column
from uv_audit import audit
from uv_console import read, save_reopen, sha, viewer, write


def png(path, pixels):
    """Lossless byte masks and engineering diagrams, top row first."""
    h, w, channels = pixels.shape
    require(pixels.dtype == np.uint8 and channels in (3, 4), 'expected byte RGB or RGBA')
    with path.open('xb') as fp:
        fp.write(b'\x89PNG\r\n\x1a\n')
        def chunk(name, value):
            fp.write(struct.pack('>I', len(value)) + name + value +
                     struct.pack('>I', zlib.crc32(name+value)))
        chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2 if channels == 3 else 6, 0, 0, 0))
        encoder = zlib.compressobj(5)
        for row in pixels:
            buf = encoder.compress(b'\0'+row.tobytes())
            if buf:
                chunk(b'IDAT', buf)
        chunk(b'IDAT', encoder.flush())
        chunk(b'IEND', b'')


def checker(path, size):
    # Two asymmetric axes, alternating tiles, a +V arrow and coded row/column bars.
    cell = size//8
    image = np.empty((size, size, 3), dtype=np.uint8)
    y, x = np.mgrid[:cell, :cell]/cell
    arrow = ((abs(x-.48) < .035) & (y > .27) & (y < .77)) | (
        (y > .14) & (y < .43) & (abs(x-.48) < (y-.14)*.68))
    for row in range(8):
        for col in range(8):
            tile = image[row*cell:(row+1)*cell, col*cell:(col+1)*cell]
            tile[:] = (58, 76, 91) if (row+col) % 2 else (169, 186, 196)
            tile[arrow] = [247, 249, 244]
            tile[(y > .91) & (x < (col+1)*.1)] = [255, 172, 69]
            tile[(x < .08) & (y > 1-(8-row)*.1)] = [71, 237, 204]
    png(path, image)


def diagrams(out, mesh, report):
    size = report['size']
    uv = mesh.uv[report['layer']].astype(float)
    xy = np.stack([uv[:, 0], 1-uv[:, 1]], axis=1)*size
    ids = np.zeros((size, size), dtype=np.int32)
    region = np.empty(len(mesh.normals), dtype=int)
    for item in report['islands']:
        region[item['faces']] = item['id']+1
    for i, (a, b, c) in enumerate(xy[mesh.tris]):
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int), size)
        b, c = b-a, c-a
        det = b[0]*c[1]-c[0]*b[1]
        for start in range(y0, y1, 128):
            stop = min(y1, start+128)
            y, x = np.ogrid[start:stop, x0:x1]
            u, v = x+.5-a[0], y+.5-a[1]
            s, t = (u*c[1]-v*c[0])/det, (b[0]*v-b[1]*u)/det
            ids[start:stop, x0:x1][(s >= 0) & (t >= 0) & (s+t <= 1)] = region[mesh.tri_faces[i]]
    paint = np.zeros((size, size, 4), dtype=np.uint8)
    paint[ids > 0] = 255
    png(out/'mask.png', paint)
    palette = np.array([[0, 0, 0, 0]] + [[60+(k*83)%179, 60+(k*131)%179, 60+(k*47)%179, 255]
                        for k in range(1, len(report['islands'])+1)], dtype=np.uint8)
    png(out/'islands.png', palette[ids])
    pixel_counts = np.bincount(ids.ravel(), minlength=len(palette)).tolist()[1:]
    paint[:] = 0
    borders = set(report['open_edges']+report['cross_island']+report['inner_slits'])
    for i, a in enumerate(xy):
        b = xy[mesh.next[i]]
        n = int(np.ceil(abs(b-a).max()))+1
        x, y = np.clip(np.linspace(a, b, n).astype(int), 0, size-1).T
        paint[y, x] = [251, 101, 65, 255] if mesh.lines[i] in borders else [42, 64, 79, 180]
    png(out/'wire.png', paint)
    return pixel_counts


def plug(obj, image_path, layer, append=False):
    mat = bpy.data.materials.new('DAPS.'+image_path.stem)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    uv = tree.nodes.new('ShaderNodeUVMap')
    uv.uv_map = layer
    tex = tree.nodes.new('ShaderNodeTexImage')
    img = bpy.data.images.load(str(image_path.resolve()), check_existing=False)
    img.colorspace_settings.name = 'sRGB'
    if bpy.data.filepath:
        img.filepath_raw = bpy.path.relpath(str(image_path.resolve()))
    tex.image = img
    shader = tree.nodes.new('ShaderNodeBsdfPrincipled')
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    uv.location, tex.location, shader.location, output.location = (-800, 0), (-570, 0), (-210, 0), (130, 0)
    tree.links.new(uv.outputs['UV'], tex.inputs['Vector'])
    tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    tree.links.new(shader.outputs['BSDF'], output.inputs['Surface'])
    tree.nodes.active = tex
    if not append:
        previous = list(obj.data.materials)
        obj.data.materials.clear()
        for old in previous:
            if old and old.users == 0 and old.name.startswith('DAPS.'):
                bpy.data.materials.remove(old)
        for old in list(bpy.data.images):
            if not old.users and old.filepath and old != img:
                bpy.data.images.remove(old)
    obj.data.materials.append(mat)
    if not append:
        for f in obj.data.polygons:
            f.material_index = 0
    return tuple(img.size)


def verify_material(obj, path, expected_size, layer, slot=None):
    if slot is None:
        require(len(obj.material_slots) == 1 and all(p.material_index == 0 for p in obj.data.polygons),
                'unexpected material routing')
        slot = 0
    tree = obj.material_slots[slot].material.node_tree
    def upstream(node, name, kind, socket):
        links = node.inputs[name].links
        require(len(links) == 1 and links[0].from_node.type == kind and
                links[0].from_socket.name == socket, f'miswired {name}')
        return links[0].from_node
    out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    shader = upstream(out, 'Surface', 'BSDF_PRINCIPLED', 'BSDF')
    tex = upstream(shader, 'Base Color', 'TEX_IMAGE', 'Color')
    uv = upstream(tex, 'Vector', 'UVMAP', 'UV')
    img = tex.image
    require(uv.uv_map == layer and layer in obj.data.uv_layers, 'wrong UV sample layer')
    require(img and img.filepath.startswith('//') and Path(bpy.path.abspath(img.filepath)).resolve()
            == path.resolve() and img.colorspace_settings.name == 'sRGB' and not img.packed_file,
            'wrong relative path, image packing or color space')
    img.reload()
    require(tuple(img.size) == (expected_size, expected_size) and img.has_data, 'image unavailable')
    return dict(layer=layer, path=img.filepath, sha256=sha(path), color_space='sRGB',
                size=expected_size, route='UV Map > Image Texture > Principled Base Color > Surface')


def preview(obj, result, out, checker_path, paint=None, mapping=None):
    from uv_console import HTML_PREVIEW
    if not HTML_PREVIEW:
        return
    mesh = Mesh(obj)
    tri_errors = set(result['zero_triangles']+result['reversed_triangles'])
    for pair in result['overlaps']:
        tri_errors.update(pair)
    errors = {int(mesh.tri_faces[k]) for k in tri_errors}
    errors.update(int(mesh.faces[i]) for i in result['outside_loops'])
    for item in result['near_islands']:
        for k in item['islands']:
            errors.update(result['islands'][k]['faces'])
    encode = lambda b: base64.b64encode(b).decode('ascii')
    notes = []
    for label, items in [('同岛剪口', result['inner_slits']), ('分叉点', result['cut_graph']['branches']),
                         ('标缝未断', result['marked_continuous']), ('未标断边', result['unmarked_cuts'])]:
        if items:
            notes.append(f'{label} {len(items)}')
    if len(result['islands']) > 1:
        notes.append(f"最小岛 {min(len(item['faces']) for item in result['islands'])} 面")
    extra = dict(uv=encode(mesh.uv[result['layer']].tobytes()), errors=sorted(errors),
                 islands=result['islands'], notes='　'.join(notes),
                 part=obj.get('part', obj.name), checker=encode(checker_path.read_bytes()),
                 qa=f"{result['layer']}　·　{result['island_count']} 岛　·　{result['size']} px\n"
                    f"重叠 {len(result['overlaps'])} 对　反向 {len(result['reversed_triangles'])} 片　"
                    f"外边距 {result['border_px']:.2f} px\n"
                    f"拉伸比 P95　{result['stretch_p50_p95_max'][1]:.2f}　·　"
                    + ('已拦截，查 audit.json' if result['status'] == 'blocked' else '待看片'))
    if mapping:
        extra['baseFaces'] = mapping['faces']
        extra['baseEdges'] = mapping['edges']
        extra['baseToken'] = mapping['base_token']
        extra['baseName'] = mapping.get('base_name', mesh.source[:10])
    if paint:
        extra['paint'] = encode(paint.read_bytes())
    viewer(mesh, out/'index.html', extra)


def review(obj, layer, args, mapping=None):
    require(len([o for o in bpy.context.scene.objects if o.type == 'MESH']) == 1 and
            len(obj.material_slots) <= 1 and obj.data.users == 1 and
            not obj.data.animation_data and not obj.animation_data,
            'isolate one local static mesh, one atlas, no shared mesh or animation')
    out = args.out
    direction = out/'direction.png'
    checker(direction, args.size)
    src = Mesh(obj)
    if mapping is None and obj.get('base_token'):
        mapping = dict(base_token=obj['base_token'], base_name=obj.get('base_name', src.source[:10]))
        for key, name in [('faces', 'base_face'), ('vertices', 'base_vertex'), ('edges', 'base_edge')]:
            require(name in obj.data.attributes, 'missing base mapping, reselect this patch')
            mapping[key] = column(obj.data.attributes[name].data, 'value').tolist()
        write(out/'mapping.json', mapping)
    require(layer in src.uv, 'specified UV layer not found')
    obj.data.uv_layers.active = obj.data.uv_layers[layer]
    obj.data.uv_layers[layer].active_render = True
    plug(obj, direction, layer)
    path = out/'candidate.blend'
    obj = save_reopen(obj, path)
    check = verify_material(obj, direction, args.size, layer)
    mesh = Mesh(obj)
    require(mesh.geometry == src.geometry and np.array_equal(mesh.uv[layer], src.uv[layer]),
            'geometry or UV drift')
    result = audit(mesh, layer, args.size, args.padding)
    if result['status'] != 'blocked':
        counts = diagrams(out, mesh, result)
        result['island_pixels'] = counts
        if 0 in counts:
            result['blocking']['subpixel_islands'] = counts.count(0)
            result['status'] = 'blocked'
    write(out/'audit.json', result)
    preview(obj, result, out, direction, mapping=mapping)
    summary = dict(status=result['status'], token=mesh.token, uv_sha256=result['uv_sha256'],
                   candidate_sha256=sha(path), blocking=result['blocking'], islands=result['island_count'],
                   geometry=mesh.geometry, size=args.size, padding=args.padding, layer=layer,
                   reopened=check, source_sha256=mesh.source)
    if result['status'] != 'blocked':
        write(out/'template.json', dict(schema='daps.paint.1', **summary,
              part=obj.get('part', obj.name), maps={p.name: sha(p) for p in out.glob('*.png')},
              audit_sha256=sha(out/'audit.json'), mapping_sha256=sha(out/'mapping.json') if mapping else None))
    return summary


def bind(obj, args):
    manifest = read(args.manifest)
    mesh = Mesh(obj)
    require(manifest['schema'] == 'daps.paint.1' and manifest['status'] == 'needs_visual_review' and
            manifest['candidate_sha256'] == sha(args.source) and mesh.token == manifest['token'] and
            mesh.source == manifest['source_sha256'], 'stale template or different asset')
    root, out = args.manifest.parent, args.out
    for filename in ('direction.png', 'wire.png', 'mask.png', 'islands.png'):
        require(sha(root/filename) == manifest['maps'][filename], 'template changed')
    require(sha(root/'audit.json') == manifest['audit_sha256'], 'audit changed')
    mapping = None
    if manifest['mapping_sha256']:
        require(sha(root/'mapping.json') == manifest['mapping_sha256'], 'source mapping changed')
        mapping = read(root/'mapping.json')
        write(out/'mapping.json', mapping)
    layer, size = manifest['layer'], manifest['size']
    verify_material(obj, root/'direction.png', size, layer)
    result = audit(mesh, layer, size, manifest['padding'])
    require(result['status'] != 'blocked' and result['uv_sha256'] == manifest['uv_sha256'],
            'current UV no longer matches')
    if args.cmd == 'canvas':
        canvas = out/'paint-here.png'
        png(canvas, np.full((size, size, 3), 255, dtype=np.uint8))
        plug(obj, canvas, layer)
        obj.data.uv_layers.active = obj.data.uv_layers[layer]
        obj.data.uv_layers[layer].active_render = True
        dest = out/'draw.blend'
        obj = save_reopen(obj, dest)
        check = verify_material(obj, canvas, size, layer)
        return dict(status='blank_canvas', reopened=check, template_sha256=sha(args.manifest),
                    uv_sha256=result['uv_sha256'], source_sha256=mesh.source, draw_sha256=sha(dest))
    paint = out/'basecolor.png'
    require(args.paint.suffix.lower() == '.png' and sha(args.paint) not in manifest['maps'].values(),
            'supply new painted PNG, not a diagnostic map')
    with args.paint.open('rb') as fp:
        head = fp.read(24)
    require(head[:8] == b'\x89PNG\r\n\x1a\n' and head[12:16] == b'IHDR' and
            struct.unpack('>II', head[16:24]) == (size, size), 'wrong PNG dimensions')
    if (args.paint.parent/'report.json').exists():
        desc = read(args.paint.parent/'report.json')
        if desc.get('status') == 'blank_canvas':
            require(desc['template_sha256'] == sha(args.manifest), 'canvas belongs to another template')
            require(desc['reopened']['sha256'] != sha(args.paint), 'blank canvas is unchanged')
    shutil.copyfile(args.paint, paint)
    require(plug(obj, paint, layer) == (size, size), 'wrong image dimensions')
    dest = out/'paint.blend'
    obj = save_reopen(obj, dest)
    check = verify_material(obj, paint, size, layer)
    require(sha(args.paint) == check['sha256'], 'paint file changed')
    after = Mesh(obj)
    require(after.geometry == mesh.geometry and np.array_equal(after.uv[layer], mesh.uv[layer]),
            'paint changed geometry or UV')
    preview(obj, result, out, root/'direction.png', paint, mapping)
    write(out/'audit.json', result)
    return dict(status='needs_visual_review', reopened=check, paint_blend_sha256=sha(dest),
                template_sha256=sha(args.manifest), uv_sha256=result['uv_sha256'],
                size=size, layer=layer, padding=manifest['padding'], source_sha256=mesh.source,
                mapping_sha256=sha(out/'mapping.json') if mapping else None, token=after.token)
