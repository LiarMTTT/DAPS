"""Read and fingerprint direct Principled sampling chains in an isolated Blender process."""
import hashlib
from pathlib import Path
import bpy
import numpy as np
from uv_mesh import Mesh, column, fingerprint, require
from uv_console import sha


def upstream(target, socket, kind, output=None):
    links = target.inputs[socket].links
    require(len(links) == 1 and links[0].is_valid and not links[0].is_muted, 'missing or muted input: '+socket)
    edge = links[0]
    require(edge.from_node.type == kind and not edge.from_node.mute, 'inspect custom shader by hand: '+socket)
    if output:
        require(edge.from_socket.name == output, 'unexpected channel: '+socket)
    return edge.from_node


def digest_image(image):
    if image.packed_file:
        return hashlib.sha256(image.packed_file.data).hexdigest()
    path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
    require(path.is_file(), 'missing texture: '+image.name)
    return sha(path)


def image_data(tex, obj, space, cache):
    image = tex.image
    require(image and image.source == 'FILE' and image.type == 'IMAGE' and not image.is_dirty,
            'use a saved, single-file image or a packed copy')
    require(image.colorspace_settings.name == space, 'wrong color space: '+image.name)
    require(tex.projection == 'FLAT', 'non-flat projection requires separate inspection')
    vector = tex.inputs['Vector']
    layer = ''
    if vector.is_linked:
        node = upstream(tex, 'Vector', 'UVMAP', 'UV')
        require(not node.from_instancer, 'instance UV mapping is outside the static route')
        layer = node.uv_map
    if not layer:
        layers = [u.name for u in obj.data.uv_layers if u.active_render]
        require(len(layers) == 1, 'ambiguous active render UV')
        layer = layers[0]
    require(layer in obj.data.uv_layers, 'missing UV layer: '+layer)
    key = image.as_pointer()
    if key not in cache:
        digest = digest_image(image)
        require(min(image.size) > 0 and image.has_data, 'image could not be decoded: '+image.name)
        cache[key] = dict(sha256=digest, size=list(image.size), color_space=space,
                          stored='packed' if image.packed_file else
                          ('relative' if image.filepath.startswith('//') else 'absolute'))
    return cache[key] | dict(layer=layer, interpolation=tex.interpolation, extension=tex.extension)


def inspect_slot(obj, slot, cache):
    require(0 <= slot < len(obj.material_slots), 'missing material slot')
    material = obj.material_slots[slot].material
    require(material and material.node_tree, 'missing material nodes')
    nodes = material.node_tree.nodes
    outputs = [n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    require(len(outputs)==1, 'ambiguous active output')
    bs = upstream(outputs[0], 'Surface', 'BSDF_PRINCIPLED', 'BSDF')
    base = upstream(bs, 'Base Color', 'TEX_IMAGE', 'Color')
    info = dict(index=slot, name=material.name, base=image_data(base,obj,'sRGB',cache),
                active_base=nodes.active==base, orm=None, occlusion=False)
    if any(bs.inputs[k].is_linked for k in ('Roughness','Metallic')):
        rg = upstream(bs, 'Roughness', 'SEPARATE_COLOR', 'Green')
        require(rg.mode=='RGB' and upstream(bs,'Metallic','SEPARATE_COLOR','Blue') == rg,
                'roughness/metallic must sample G/B from the same ORM texture')
        orm = upstream(rg,'Color','TEX_IMAGE','Color')
        info['orm'] = image_data(orm,obj,'Non-Color',cache)
        require(info['orm']['layer']==info['base']['layer'], 'ORM layer differs from Base Color')
        refs = [n for n in nodes if n.type=='GROUP' and n.node_tree and
                n.node_tree.name=='glTF Material Output' and 'Occlusion' in n.inputs]
        if refs:
            require(len(refs)==1 and upstream(refs[0],'Occlusion','SEPARATE_COLOR','Red')==rg,
                    'AO must sample ORM.R')
            info['occlusion'] = True
    return info


def bound_images(obj, mesh, faces, layer, cache):
    """Only attest an original when the whole atlas uses one supported image/UV route."""
    try:
        slots = np.unique(mesh.slots[faces]).tolist()
        bindings = [inspect_slot(obj,k,cache) for k in slots]
    except (ValueError, KeyError, OSError, RuntimeError) as e:
        return dict(base=None, orm=None, reason=str(e))
    if len({b['base']['sha256'] for b in bindings})!=1 or any(b['base']['layer']!=layer for b in bindings):
        return dict(base=None, orm=None, reason='atlas does not match a single sampled base and UV layer')
    orm = {(b['orm'] or {}).get('sha256') for b in bindings}
    return dict(base=bindings[0]['base']['sha256'], orm=next(iter(orm)) if len(orm)==1 else None)


def model_facts(obj):
    mesh = Mesh(obj)
    m = obj.data
    coords = np.zeros((len(mesh.verts),2),dtype='<f4')
    face_maps = np.zeros((len(mesh.slots),32),dtype='u1')
    warnings, materials, cache = [], [], {}
    for k in np.unique(mesh.slots).tolist():
        item = inspect_slot(obj,k,cache)
        rows = mesh.slots==k
        item['faces'] = int(rows.sum())
        if not item['active_base']:
            warnings.append(f'slot {k}: active texture is not the base color')
        if item['orm'] and not item['occlusion']:
            warnings.append(f'slot {k}: no glTF occlusion connection')
        if item['base']['interpolation']=='Closest':
            warnings.append(f'slot {k}: nearest filtering')
        if not m.uv_layers.active or m.uv_layers.active.name != item['base']['layer']:
            warnings.append(f'slot {k}: active editing UV differs from shader UV')
        for tex in (item['base'],item['orm']):
            if tex and tex['stored']=='absolute':
                warnings.append(f'slot {k}: external absolute path')
        loops = rows[mesh.faces]
        coords[loops] = mesh.uv[item['base']['layer']][loops]
        # Compare actual per-face samplers. Object names, slot splitting, storage and transforms may differ.
        def sampler(t):
            if t:
                return [t[key] for key in ('sha256','size','color_space','interpolation','extension')]
        h = fingerprint(sampler(item['base']),sampler(item['orm']),item['occlusion'])
        face_maps[rows] = np.frombuffer(bytes.fromhex(h),dtype='u1')
        materials.append(item)
    require(np.isfinite(coords).all(), 'nonfinite sampled UV')
    if len(materials)>len({t['base']['sha256'] for t in materials}):
        warnings.append('multiple display slots share a base image; check MATERIAL versus TEXTURE')
    normals = column(m.corner_normals,'vector',3,'<f4')
    geometry = fingerprint(mesh.local,mesh.starts,mesh.verts,mesh.tris)
    uv = fingerprint(geometry,coords)
    return dict(object=obj.name, token=mesh.token, vertices=len(mesh.xyz), faces=len(mesh.normals),
                triangles=len(mesh.tris), geometry_sha256=geometry, uv_sha256=uv,
                normals_sha256=fingerprint(normals), appearance_sha256=fingerprint(uv,face_maps),
                materials=materials, unique_images=len(cache), warnings=warnings,
                scope='base mesh, actual UVs, Base Color and optional ORM routing. Lighting and other shader parameters excluded.')


def equal_sampling(first, second):
    fields = ('geometry_sha256','uv_sha256','normals_sha256','appearance_sha256')
    unequal = [field for field in fields if first[field]!=second[field]]
    require(not unequal, 'comparison differs: '+', '.join(unequal))
    return dict(equal=True, fields=list(fields), object=first['object'], reference=second['object'])
