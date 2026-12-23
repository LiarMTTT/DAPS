"""Optional live sync for a verified two-object joint in Blender 5.3. No face search or joining."""
import bpy
import numpy as np
from fit_math import need
from fit_source import coords
from fit_joint import paired_metrics


def _fan(mesh,rim):
    ids=coords(mesh.loops,'vertex_index',1,np.int32).ravel()
    fans=[np.flatnonzero(ids==i) for i in rim]
    need(all(len(f) for f in fans),'rim without a polygon')
    return fans


def measure_joint(body,head,body_ring,head_ring,graph=None):
    """Same dependency graph. Normals include all corners touching the cut, not just one per point."""
    def read(o,rim):
        if graph is not None:
            o=o.evaluated_get(graph)
        m=o.data
        matrix=np.asarray(o.matrix_world,dtype=float)
        rim=list(rim)
        need(all(isinstance(i,(int,np.integer)) and not isinstance(i,(bool,np.bool_)) and
                 0<=i<len(m.vertices) for i in rim) and len(set(rim))==len(rim),'invalid rim vertex')
        xyz=coords(m.vertices)[rim]@matrix[:3,:3].T+matrix[:3,3]
        ns=coords(m.corner_normals,'vector')@np.linalg.inv(matrix[:3,:3])
        return xyz,[ns[f] for f in _fan(m,rim)]
    b,bn=read(body,body_ring)
    h,hn=read(head,head_ring)
    values=paired_metrics(b,h,[v[0] for v in bn],[v[0] for v in hn])
    # A deliberately sharp edge inside the joint is not a smooth skin transition.
    pairs=np.asarray([(x,y) for p,q in zip(bn,hn) for x in p for y in q])
    a,z=pairs.transpose(1,0,2)
    need(np.all(np.linalg.norm(pairs,axis=-1)>1.e-8),'invalid corner normal')
    angles=np.rad2deg(np.arctan2(np.linalg.norm(np.cross(a,z),axis=1),np.sum(a*z,axis=1)))
    ends=np.cumsum([len(p)*len(q) for p,q in zip(bn,hn)])
    values['worst_normal']=int(np.searchsorted(ends,np.argmax(angles),side='right'))
    values['normal_deg']=float(angles.max())
    values['corner_comparisons']=len(pairs)
    return values


def live_joint(body, head, body_ring, head_ring, tolerance_mm=.01):
    """Use only on an editable copy with matching rest positions and verified, stable index order.
    Re-evaluate the face after expressions. Close floating-point drift and use the face's
    fitted smooth normal at the matched body corners. Above tolerance, allow detachment.
    """
    need(hasattr(bpy.types,'GeometryNodeSetMeshNormal'),'Set Mesh Normal required')
    need(body!=head and body.type==head.type=='MESH' and body.data.users==1 and head.data.users==1,
         'two independent mesh copies required')
    need(len(body_ring)==len(head_ring)>=3 and len(set(body_ring))==len(set(head_ring))==len(body_ring),
         'invalid pairing')
    need(0<tolerance_mm<=.1,'joint tolerance in millimetres')
    for o,ids in [(body,body_ring),(head,head_ring)]:
        need(not o.library and not o.data.library and 0<=min(ids)<=max(ids)<len(o.data.vertices),
             'invalid local mesh indices')
        need(all(m.type in {'ARMATURE','LATTICE'} for m in o.modifiers),'verify modifier point/loop order')
    need(measure_joint(body,head,body_ring,head_ring)['gap_mm']<tolerance_mm,'uncalibrated rest joint')
    body_ring,head_ring=list(body_ring),list(head_ring)
    names=('FIT.join.point','FIT.join.corner')
    need(not any(n in body.data.attributes for n in names),'joint already registered')
    corners=[int(f[0]) for f in _fan(head.data,head_ring)]
    for name,indices in zip(names,(head_ring,corners)):
        x=body.data.attributes.new(name,'INT','POINT')
        a=np.full(len(body.data.vertices),-1,np.int32)
        a[body_ring]=indices
        x.data.foreach_set('value',a)
    ng=bpy.data.node_groups.new('FIT · '+head.name+' · 颈口对位','GeometryNodeTree')
    ng.is_modifier=True
    for mode in ('INPUT','OUTPUT'):
        ng.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
    def new(typ,label,x,y):
        node=ng.nodes.new(typ)
        node.label=label
        node.location=x,y
        node.width=166
        return node
    link=ng.links.new
    entry=new('NodeGroupInput','身体',-1060,580)
    end=new('NodeGroupOutput','保留两张网格',940,540)
    target=new('GeometryNodeObjectInfo','独立头模',-1090,250)
    target.transform_space='RELATIVE'
    target.inputs['Object'].default_value=head
    pos=new('GeometryNodeInputPosition','当前坐标',-1090,-50)
    norm=new('GeometryNodeInputNormal','面角法线',-1090,-620)
    def sample(index,domain,value,y,label):
        attr=new('GeometryNodeInputNamedAttribute',label,-1090,y)
        attr.data_type='INT'
        attr.inputs['Name'].default_value=names[index]
        x=new('GeometryNodeSampleIndex',label+' · 取值',-775,y+165)
        x.data_type='FLOAT_VECTOR'
        x.domain=domain
        x.clamp=False
        link(target.outputs['Geometry'],x.inputs['Geometry'])
        link(value,x.inputs['Value'])
        link(attr.outputs['Attribute'],x.inputs['Index'])
        return x.outputs['Value'],attr.outputs['Attribute'],attr.outputs['Exists']
    p,index,exists=sample(0,'POINT',pos.outputs['Position'],-166,'对位点号')
    n,_,_=sample(1,'CORNER',norm.outputs['Normal'],-470,'对位面角号')
    cmp=new('FunctionNodeCompare','只选颈口',-760,384)
    cmp.data_type='INT'
    cmp.operation='GREATER_EQUAL'
    def socket(node,name):
        return next(x for x in node.inputs if x.name==name and x.enabled)
    link(index,socket(cmp,'A'))
    socket(cmp,'B').default_value=0
    d=new('ShaderNodeVectorMath','分开时自动脱开',-510,120)
    d.operation='DISTANCE'
    link(p,d.inputs[0])
    link(pos.outputs['Position'],d.inputs[1])
    close=new('FunctionNodeCompare','仅修正浮点误差',-280,120)
    close.data_type='FLOAT'
    close.operation='LESS_THAN'
    link(d.outputs['Value'],close.inputs[0])
    close.inputs[1].default_value=tolerance_mm*.001
    size=new('GeometryNodeAttributeDomainSize','原头模点数检查',-760,-600)
    size.component='MESH'
    link(target.outputs['Geometry'],size.inputs['Geometry'])
    length=new('FunctionNodeCompare','缺少头模就停用',-510,-490)
    length.data_type='INT'
    length.operation='EQUAL'
    link(size.outputs['Point Count'],socket(length,'A'))
    socket(length,'B').default_value=len(head.data.vertices)
    def both(a,b,x,y):
        z=new('FunctionNodeBooleanMath','',x,y)
        z.operation='AND'
        link(a,z.inputs[0])
        link(b,z.inputs[1])
        return z.outputs[0]
    selected=both(both(cmp.outputs[0],exists,-505,405),both(close.outputs[0],length.outputs[0],-65,55),130,302)
    move=new('GeometryNodeSetPosition','清除接口浮点误差',360,560)
    link(entry.outputs['Geometry'],move.inputs['Geometry'])
    link(selected,move.inputs['Selection'])
    link(p,move.inputs['Position'])
    pick=new('GeometryNodeSwitch','保留其余法线',357,80)
    pick.input_type='VECTOR'
    link(selected,pick.inputs['Switch'])
    link(norm.outputs['Normal'],pick.inputs['False'])
    link(n,pick.inputs['True'])
    store=new('GeometryNodeSetMeshNormal','两侧同向',650,550)
    store.mode='FREE'
    store.domain='CORNER'
    link(move.outputs['Geometry'],store.inputs['Mesh'])
    link(pick.outputs['Output'],store.inputs['Custom Normal'])
    link(store.outputs['Mesh'],end.inputs['Geometry'])
    mod=body.modifiers.new('FIT · 颈口对位','NODES')
    mod.node_group=ng
    return mod
