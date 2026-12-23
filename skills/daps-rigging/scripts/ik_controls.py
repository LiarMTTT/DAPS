"""Native pole-driven two-link IK for an existing FK control armature. Blender background only.
Do not invoke on the deform skeleton. Attach to an isolated copy after checking bone ownership.
"""
import sys
import math
import bpy
from mathutils import Vector, Matrix

def need(ok,why):
    if not ok:
        raise ValueError(why)

def describe(ctrl, rows):
    need(ctrl.type=='ARMATURE' and ctrl.data.users==1 and not ctrl.library and not ctrl.data.library,
         'local single-user controller required')
    need(all(abs(ctrl.matrix_world[i][j]-float(i==j))<1.e-6 for i in range(4) for j in range(4)),
         'use identity object transforms')
    used=set()
    new=set()
    plans=[]
    for row in rows:
        u,v,w=(row[t] for t in ('upper','lower','tip'))
        need({u,v,w}.isdisjoint(used) and len({u,v,w})==3,'double ownership')
        used.update([u,v,w])
        need(all(n in ctrl.data.bones for n in (u,v,w)),'missing chain member')
        a,b,c=[ctrl.data.bones[n] for n in (u,v,w)]
        need(b.parent==a and c.parent==b and a.parent,'broken chain or missing shoulder/hip parent')
        need(not c.use_connect,'tip must allow independent contact correction')
        need(all(not x.use_deform and not ctrl.pose.bones[x.name].constraints for x in (a,b,c)),
             'work on free controls, preserve existing constraints')
        need((a.tail_local-b.head_local).length<1.e-6 and (b.tail_local-c.head_local).length<1.e-6,
             'endpoints do not meet')
        length=[(x.tail_local-x.head_local).length for x in (a,b)]
        need(min(length)>1.e-5,'zero length link')
        keys=[row['goal'],row['pole'],'solve.'+u,'solve.'+v,'roll.'+u,'roll.'+v,'socket.'+u]
        need(len(set(keys))==7 and all(n and len(n.encode())<=60 and not ctrl.data.bones.get(n)
             and '\0' not in n and n not in new for n in keys),'control name collision')
        new.update(keys)
        base=a.head_local.copy()
        tip=c.head_local.copy()
        plane=(b.head_local-base).cross(tip-base)
        need(plane.length>length[0]*length[1]*1.e-4,'specify a slightly bent bind chain')
        # Place the pole on the anatomical side of the existing bend.
        delta=(tip-base).normalized()
        middle=(b.head_local-base)
        pole=base+middle+sum(length)*.7*(middle-delta*middle.dot(delta)).normalized()
        plans.append(dict(row,anchor=a.parent.name,start=base,end=tip,aim=pole,length=length,
                          mechanisms=keys[2:4],twists=keys[4:6],socket=keys[-1]))
    need(plans and all(p['anchor'] not in used for p in plans),'interdependent IK roots')
    return plans

def add_controls(ctrl, rows, *, controls='IK', internals='Mechanism', shapes=None):
    """Add a non-stretching solver, pole, destination and independent roll axes per chain.
    Goal and pole translations are in armature space. Pole applies to the first two links.
    The caller owns animation, editability, limit checks, and save to a new path.
    """
    need(bpy.app.background and all(x in sys.argv for x in ['--offline-mode','--disable-autoexec','--factory-startup']),
         'use an isolated offline work copy')
    need(bpy.context.mode=='OBJECT' and controls and internals and controls!=internals,'invalid collection setup')
    need(not any(ctrl.data.collections_all.get(k) for k in (controls,internals)),'choose fresh bone collections')
    plans=describe(ctrl,rows)
    bpy.ops.object.select_all(action='DESELECT')
    ctrl.hide_set(False)
    ctrl.select_set(True);bpy.context.view_layer.objects.active=ctrl
    bpy.ops.object.mode_set(mode='EDIT')
    edit=ctrl.data.edit_bones
    y=Vector((0.,1.,0.))
    def add(name,head,tail,parent=None,connect=False):
        bone=edit.new(name)
        need(bone.name==name,'unexpected rename')
        bone.head=head;bone.tail=tail;bone.roll=0.
        if parent:
            bone.parent=edit[parent];bone.use_connect=connect
        bone.use_deform=False
        return bone
    try:
        for p in plans:
            a,b=p['length']
            start=p['start']
            k,l=p['mechanisms']
            # A small coplanar rest bend prevents a zero Jacobian. The solver uses its local X as pole.
            pivot=start+Vector((.16,(1-.16**2)**.5,0))*a
            end=pivot+Vector((-.16,(1-.16**2)**.5,0))*b
            add(k,start,pivot,p['anchor'])
            add(l,pivot,end,k,True)
            # Independent origin avoids feeding the IK solution back into its own target.
            add(p['socket'],start,start+y*a*.15,p['anchor'])
            add(p['twists'][0],start,pivot,k)
            add(p['twists'][1],pivot,end,l)
            add(p['goal'],p['end'],p['end']+y*(a+b)*.125)
            add(p['pole'],p['aim'],p['aim']+y*(a+b)*.09)
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    group=ctrl.data.collections.new(controls)
    internal=ctrl.data.collections.new(internals)
    bs=ctrl.pose.bones
    for p in plans:
        for key in [p['goal'],p['pole'],p['socket'],*p['mechanisms'],*p['twists']]:
            b=ctrl.data.bones[key]
            for coll in list(b.collections):coll.unassign(b)
            handle=key in (p['goal'],p['pole'])
            (group if handle else internal).assign(b)
            pb=bs[key]
            pb.lock_scale=(True,)*3
            pb.rotation_mode='XYZ' if key in p['twists'] else 'QUATERNION'
            if not handle:continue
            is_pole=key==p['pole']
            if is_pole:
                pb.lock_rotation=(True,)*3;pb.lock_rotations_4d=True;pb.lock_rotation_w=True
            b.color.palette='CUSTOM'
            b.color.custom.normal=(1.,.71,.09) if is_pole else p.get('color',(.15,.83,1.))
            b.color.custom.select=(1.,.87,.27);b.color.custom.active=(1.,1.,.91)
            if shapes:
                pb.custom_shape=shapes['pole' if is_pole else 'goal']
                pb.use_custom_shape_bone_size=False
                pb.custom_shape_scale_xyz=(p.get('radius',.15*min(p['length']))*(.62 if is_pole else 1),)*3
            pb['daps_handle']='pole' if is_pole else 'target'
        a,b=p['length']
        limit=min(min(a,b)*.001,(a+b-(p['end']-p['start']).length)*.45)
        limit=max(limit,min(a,b)*1.e-5)
        for mode,distance in [('LIMITDIST_INSIDE',a+b-limit),('LIMITDIST_OUTSIDE',abs(a-b)+limit)]:
            stop=bs[p['goal']].constraints.new('LIMIT_DISTANCE')
            stop.name='Reach · '+('outer' if mode=='LIMITDIST_INSIDE' else 'inner')
            stop.target=ctrl;stop.subtarget=p['socket']
            stop.owner_space='WORLD';stop.target_space='WORLD'
            stop.limit_mode=mode;stop.distance=distance
            stop.use_transform_limit=True
        joint=bs[p['mechanisms'][1]]
        ik=joint.constraints.new('IK');ik.name='Position and pole'
        ik.target=ctrl;ik.subtarget=p['goal'];ik.pole_target=ctrl;ik.pole_subtarget=p['pole']
        ik.pole_angle=0.;ik.chain_count=2;ik.use_stretch=False;ik.use_tail=True;ik.use_rotation=False
        for key in p['mechanisms']:bs[key].ik_stretch=0.
        for source,dest in zip([p['upper'],p['lower'],p['tip']],[*p['twists'],p['goal']]):
            con=bs[source].constraints.new('COPY_TRANSFORMS')
            con.name='IK · '+p['goal'];con.target=ctrl;con.subtarget=dest
            con.owner_space='WORLD';con.target_space='WORLD';con.mix_mode='REPLACE'
        bs[p['goal']].rotation_quaternion=ctrl.data.bones[p['tip']].matrix_local.to_quaternion()
    internal.is_visible=False
    bpy.context.view_layer.update()
    return plans

def range_result(root,goal,a,b,margin=0.0):
    """Return reachability and nearest radial error. Never scale the chain."""
    need(all(math.isfinite(t) for t in (*root,*goal,a,b,margin)) and min(a,b)>margin>=0.,'invalid reach inputs')
    d=math.dist(root,goal)
    lower=abs(a-b)+margin
    upper=a+b-margin
    return {'reachable':lower<=d<=upper,'distance':d,'shortfall':max(lower-d,d-upper,0.)}

def set_destination(ctrl,p,point,pole,orientation):
    """Set a reachable goal and a non-collinear pole, without keying or saving."""
    root=ctrl.pose.bones[p['mechanisms'][0]].head.copy()
    v=Vector(point)-root;side=Vector(pole)-root
    outer=ctrl.pose.bones[p['goal']].constraints.get('Reach · outer')
    margin=sum(p['length'])-outer.distance if outer else min(p['length'])*1.e-5
    result=range_result(root,point,*p['length'],margin)
    need(result['reachable'],'unreachable goal, reposition the root or stop')
    need(v.cross(side).length>1.e-5*v.length*side.length and all(math.isfinite(x) for x in side),
         'degenerate pole plane')
    orient=orientation.to_quaternion() if isinstance(orientation,Matrix) else orientation.copy()
    need(all(math.isfinite(n) for n in orient) and orient.magnitude>1.e-8,'invalid tip orientation')
    bs=ctrl.pose.bones
    bs[p['goal']].location=Vector(point)-p['end']
    bs[p['pole']].location=Vector(pole)-p['aim']
    bs[p['goal']].rotation_quaternion=orient.normalized()
    return result
