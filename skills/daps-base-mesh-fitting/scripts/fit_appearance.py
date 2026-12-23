"""Preserve the author's material assignments and graph. Resolve only local, unchanged images."""
from pathlib import Path
import hashlib,json,os
import bpy
import numpy as np
from fit_math import digest,need
from fit_contract import file_hash


def fingerprint(o):
    """Paths are recorded separately. Source ID names can be suffixed when appending to an occupied scene."""
    def scalar(v):
        if type(v) in (bool,str,int,float):return v
        try:return list(v)
        except TypeError:return getattr(v,'name',None)
    def graph(mat):
        if not mat:return None
        x=mat.node_tree
        nodes=[]
        links=[]
        if x:
            for n in x.nodes:
                img=getattr(n,'image',None)
                extra={k:scalar(getattr(n,k)) for k in ('operation','uv_map','interpolation','extension','blend_type','space','projection') if hasattr(n,k)}
                nodes.append([n.name,n.type,n.mute,extra,
                              [img.colorspace_settings.name,img.alpha_mode] if img else None,
                              [(s.identifier,scalar(s.default_value)) for s in n.inputs if hasattr(s,'default_value')]])
            links=sorted([l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier] for l in x.links)
        return [list(mat.diffuse_color),mat.roughness,mat.metallic,nodes,links]
    me=o.data
    slots=np.empty(len(me.polygons),np.int32)
    me.polygons.foreach_get('material_index',slots)
    smooth=np.empty(len(me.polygons),bool)
    me.polygons.foreach_get('use_smooth',smooth)
    attrs=[]
    for a in me.color_attributes:
        c=np.empty(len(a.data)*4,np.float32)
        a.data.foreach_get('color',c)
        attrs.append([a.name,a.domain,a.data_type,digest(c)])
    manifest=[[(s.link,graph(s.material)) for s in o.material_slots],digest(slots,smooth),attrs,
              [(l.name,l.active_render) for l in me.uv_layers]]
    return hashlib.sha256(json.dumps(manifest,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()


def textures(obj):
    for slot in obj.material_slots:
        mat=slot.material
        if mat and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type=='TEX_IMAGE' and n.image:yield n.image


def collect(obj,folder):
    """Use an isolated input directory, never traverse the vendor's embedded path or look up remote references."""
    rows={}
    for im in textures(obj):
        if im.name in rows:continue
        need(im.source=='FILE','review tiled, generated or time-varying textures separately')
        if im.packed_file:
            rows[im.name]=dict(kind='packed',sha256=hashlib.sha256(im.packed_file.data).hexdigest())
        else:
            name=Path(im.name)
            need(name.name==im.name and name.suffix.lower() in {'.png','.jpg','.jpeg','.tif','.tiff','.exr','.tga','.psd','.bmp','.webp'},
                 'stage a checked image with a plain filename in the input directory: '+im.name)
            path=folder/name
            need(path.resolve()==path and path.is_file(),'missing original material input: '+str(path))
            rows[im.name]=dict(kind='file',sha256=file_hash(path))
    return rows


def relink_local(obj,folder,output,images):
    for im in textures(obj):
        if images[im.name]['kind']=='file':
            im.filepath_raw='//'+os.path.relpath(folder/im.name,output.parent).replace('\\','/')


def verify_assets(images,folder):
    loaded={i.name:i for i in bpy.data.images if i.source=='FILE' and (i.filepath or i.packed_file)}
    need(set(loaded)==set(images),'unexpected or missing texture dependency')
    for name,row in images.items():
        im=loaded[name]
        if row['kind']=='file':
            p=Path(bpy.path.abspath(im.filepath)).resolve()
            need(not im.packed_file and p==folder/name and file_hash(p)==row['sha256'],'texture file changed: '+name)
            im.reload()
        else:
            need(im.packed_file and hashlib.sha256(im.packed_file.data).hexdigest()==row['sha256'],'embedded texture changed')
        need(min(im.size)>0 and im.has_data,'texture did not load: '+name)


def connect_companion(obj, folder, spec):
    """Use only a pinned, explicitly selected diffuse image in an empty colour input."""
    p=folder/spec['file']
    need(p==p.resolve() and p.is_file() and file_hash(p)==spec['sha256'],'check the companion colour file')
    need(any(l.name==spec['uv'] and l.active_render for l in obj.data.uv_layers),'check render UV')
    slots=[s.material for s in obj.material_slots if s.name==spec['slot']]
    need(len(slots)==1 and slots[0].node_tree,'check target material')
    tree=slots[0].node_tree
    targets=[n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
    need(len(targets)==1 and not targets[0].inputs['Base Color'].is_linked,'do not replace an existing texture')
    im=bpy.data.images.load(str(p),check_existing=False)
    need(im.name==spec['file'] and im.colorspace_settings.name=='sRGB' and min(im.size)>0,'check companion colour format')
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.name='DAPS · Base Color'
    tex.location=targets[0].location+__import__('mathutils').Vector((-420,290))
    tex.image=im
    tree.links.new(tex.outputs['Color'],targets[0].inputs['Base Color'])
    return im
