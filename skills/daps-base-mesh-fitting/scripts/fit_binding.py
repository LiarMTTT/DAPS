"""Immutable author bindings. Exclude the placement of the whole armature and action samples."""
import hashlib,json
from fit_math import need


def _hash(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,
                                     separators=(',',':')).encode('utf8')).hexdigest()


def _properties(block):
    out={}
    for prop in block.bl_rna.properties:
        key=prop.identifier
        if key in ('rna_type','is_valid','error_rotation','error_location','is_active','active',
                   'show_expanded','is_proxy_local','show_in_editmode','show_on_cage','show_expanded','show_group_selector'):
            continue
        if prop.type in {'FLOAT','BOOLEAN','ENUM','INT','STRING'} and not prop.is_readonly:
            value=getattr(block,key)
            out[key]=list(value) if getattr(prop,'is_array',False) else value
    return out


def native_rig(rig):
    rows=[]
    for b in rig.data.bones:
        pose=rig.pose.bones[b.name]
        links=[]
        for c in pose.constraints:
            target=getattr(c,'target',None)
            need(target is None or target==rig,'external constraint')
            links.append((c.name,c.type,'self' if target==rig else None,_properties(c)))
        rows.append((b.name,b.parent.name if b.parent else None,list(b.head_local),list(b.tail_local),
                     [list(v) for v in b.matrix_local],b.inherit_scale,b.use_connect,b.use_deform,
                     b.use_inherit_rotation,b.use_local_location,b.bbone_segments,pose.rotation_mode,
                     list(pose.lock_location),list(pose.lock_rotation),list(pose.lock_scale),links))
    return _hash(rows)


def native_skin(obj, rig):
    mods=[(m.name,'self' if m.object==rig else None,_properties(m))
          for m in obj.modifiers if m.type=='ARMATURE']
    need(len([m for m in obj.modifiers if m.type=='ARMATURE' and m.object==rig])==1
         and all(m.object in (None,rig) for m in obj.modifiers if m.type=='ARMATURE'),'armature binding')
    return _hash(mods)


def check_native(obj,rig,info,exact_groups=False):
    from fit_source import mesh_identity
    need(native_rig(rig)==info['native_rig'],'rest axes, hierarchy, constraint or channel changed')
    need(native_skin(obj,rig)==info['native_skin'],'armature modifier changed')
    if exact_groups:
        need(len(obj.vertex_groups)==info['groups'],'unexpected group')
    ident=mesh_identity(obj,info['groups'])
    need(all(ident[k]==info[k] for k in ('weights','topology','uv')),'weights, topology or UV changed')
    return ident
