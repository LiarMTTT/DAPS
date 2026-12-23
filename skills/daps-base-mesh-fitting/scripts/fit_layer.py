"""A switchable downstream delta on a data-only mesh. All author key blocks remain intact."""
import bpy
import numpy as np
from fit_math import need

LAYER='DAPS · 体积修正'
DRIVER='DAPS · 逐帧位移'


def point_layer(obj,scene,frames):
    need(obj.type=='MESH' and LAYER not in obj.modifiers and not bpy.data.objects.get(DRIVER),'choose a new scene')
    n=len(obj.data.vertices)
    data=bpy.data.meshes.new(DRIVER)
    data.vertices.add(n)
    data.vertices.foreach_set('co',np.zeros(n*3,'f'))
    data.update()
    proxy=bpy.data.objects.new(DRIVER,data)
    scene.collection.objects.link(proxy)
    proxy.shape_key_add(name='Basis',from_mix=False)
    proxy.hide_render=True
    proxy.hide_set(True)
    proxy.hide_select=True
    proxy['space']='Body local • animated offset in metres • zero outside the sampled patches'
    proxy['scope']='Per-frame review cache. Disable the modifier while editing the original action.'
    need(sorted(frames)==list(range(scene.frame_start,scene.frame_end+1)),'incomplete playback')
    store={}
    for f,d in frames.items():
        values=np.asarray(d,'f')
        need(values.shape==(n,3) and np.isfinite(values).all(),'check offset dimensions')
        # Very small nonzero offsets can still change the float32 position on the penultimate frame.
        if not np.any(values):continue
        key=values.tobytes()
        if key not in store:store[key]=[]
        store[key].append(f)
    for key,indices in store.items():
        k=proxy.shape_key_add(name='Δ %03d'%indices[0],from_mix=False)
        k.data.foreach_set('co',np.frombuffer(key,dtype='f'))
        vals={n+d:0. for n in indices for d in (-1,1)}
        vals.update({n:1. for n in indices})
        for f,val in sorted(vals.items()):
            k.value=val
            need(k.keyframe_insert(data_path='value',frame=f),'volume action key')
    need(len(store)>3,'missing field variation')
    group=bpy.data.node_groups.new(LAYER,'GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        a=group.nodes.new(kind);a.location=(x,y)
        return a
    inp=node('NodeGroupInput',-280,200)
    out=node('NodeGroupOutput',530,200)
    offset=node('GeometryNodeSetPosition',270,200)
    objinfo=node('GeometryNodeObjectInfo',-520,-50)
    objinfo.transform_space='ORIGINAL'
    objinfo.inputs['Object'].default_value=proxy
    pos=node('GeometryNodeInputPosition',-290,-260)
    index=node('GeometryNodeInputIndex',-290,-370)
    sample=node('GeometryNodeSampleIndex',-10,-55)
    sample.data_type='FLOAT_VECTOR';sample.domain='POINT'
    for a,ax,b,bx in ((inp,'Geometry',offset,'Geometry'),(objinfo,'Geometry',sample,'Geometry'),
        (pos,'Position',sample,'Value'),(index,'Index',sample,'Index'),(sample,'Value',offset,'Offset'),
        (offset,'Geometry',out,'Geometry')):
        group.links.new(a.outputs[ax],b.inputs[bx])
    mod=obj.modifiers.new(LAYER,'NODES')
    mod.node_group=group
    return mod,proxy


SYNC='DAPS · 同帧采样'
METER=('DAPS · 关节参照','DAPS · 小腿参照')


def sync_layer(body,rig,scene,proximal,distal):
    """A downstream offset for a delayed internal Copy Location target. Never mute, replace or remove it.
    Valid only for pure translation over a normalized linear-skin branch. Verify against a second evaluation.
    """
    con=[c for c in distal.constraints if c.type=='COPY_LOCATION' and c.target==rig and c.subtarget==proximal.name]
    need(len(con)==1 and con[0].head_tail==1 and con[0].influence==1 and not con[0].mute and
         not con[0].use_offset and all((con[0].use_x,con[0].use_y,con[0].use_z)) and
         con[0].owner_space==con[0].target_space=='WORLD','review position target')
    need(not proximal.bone.use_relative_parent and not distal.bone.use_relative_parent and
         all(np.allclose(o.matrix_world,np.eye(4)) for o in (body,rig)) and
         not next(m for m in body.modifiers if m.type=='ARMATURE' and m.object==rig).use_deform_preserve_volume,
         'requires unscaled linear skin data')
    group=bpy.data.node_groups.new(SYNC,'GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def node(kind,x,y):
        n=group.nodes.new(kind);n.location=(x,y)
        return n
    inp=node('NodeGroupInput',-200,350)
    out=node('NodeGroupOutput',660,350)
    offset=node('GeometryNodeSetPosition',425,350)
    vector=node('ShaderNodeVectorMath',-340,40);vector.operation='SUBTRACT'
    for i,pb in enumerate([proximal,distal]):
        meter=bpy.data.objects.new(METER[i],None);scene.collection.objects.link(meter)
        meter.parent=rig;meter.parent_type='BONE';meter.parent_bone=pb.name
        meter.location=(0.,-pb.bone.length if i else 0.,0.)
        meter.empty_display_size=.007
        meter.hide_set(True);meter.hide_render=True
        info=node('GeometryNodeObjectInfo',-675,50-i*280)
        info.transform_space='RELATIVE'
        info.inputs['Object'].default_value=meter
        group.links.new(info.outputs['Location'],vector.inputs[i])
    # Derive the translation Jacobian from the untouched native deform groups.
    # The data-only scalar resides on the review proxy, never on the author's mesh.
    influence={b.name for b in (distal,*distal.children_recursive)}
    groups=[q.name for q in body.vertex_groups]
    deform={b.name for b in rig.data.bones if b.use_deform}
    def fraction(v):
        load=[(groups[g.group],g.weight) for g in v.groups if groups[g.group] in deform]
        return sum(w for name,w in load if name in influence)/(sum(w for _,w in load) or 1.)
    proxy=bpy.data.objects[DRIVER]
    attr=proxy.data.attributes.new('branch_fraction','FLOAT','POINT')
    attr.data.foreach_set('value',np.array([fraction(v) for v in body.data.vertices],'f'))
    source=node('GeometryNodeObjectInfo',-390,-285)
    source.inputs['Object'].default_value=proxy
    value=node('GeometryNodeInputNamedAttribute',-390,-565)
    value.data_type='FLOAT'
    value.inputs['Name'].default_value=attr.name
    index=node('GeometryNodeInputIndex',-390,-755)
    read=node('GeometryNodeSampleIndex',-115,-250)
    read.data_type='FLOAT';read.domain='POINT'
    amount=node('ShaderNodeVectorMath',155,46);amount.operation='SCALE'
    for a,x,b,y in ((inp,'Geometry',offset,'Geometry'),(offset,'Geometry',out,'Geometry'),
                    (source,'Geometry',read,'Geometry'),(value,'Attribute',read,'Value'),(index,'Index',read,'Index'),
                    (vector,'Vector',amount,'Vector'),(read,'Value',amount,'Scale'),(amount,'Vector',offset,'Offset')):
        group.links.new(a.outputs[x],b.inputs[y])
    # At convergence the two Blender transforms can still differ by a few float ulps.
    length=node('ShaderNodeVectorMath',-85,145);length.operation='LENGTH'
    gate=node('ShaderNodeMath',155,210);gate.operation='GREATER_THAN'
    gate.inputs[1].default_value=1.e-6
    group.links.new(vector.outputs['Vector'],length.inputs[0])
    group.links.new(length.outputs['Value'],gate.inputs[0])
    group.links.new(gate.outputs[0],offset.inputs['Selection'])
    m=body.modifiers.new(SYNC,'NODES');m.node_group=group
    body.modifiers.move(len(body.modifiers)-1,len(body.modifiers)-2)
    return m
