"""Project a DAPS controller and its separate export skeleton onto one chosen profile.
Operates on a disposable, local, opened Blender copy. Does not write files.
"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from presets import need,chains,project,UE_GUIDES
from ik_controls import add_controls


def inspect_handles(ctrl):
    b=ctrl.pose.bones
    for p in chains():
        name='solve.'+p['lower']
        need(all(k in b for k in (name,p['goal'],p['pole'],'solve.'+p['upper'])),'IK mechanisms missing')
        solvers=[c for c in b[name].constraints if c.type=='IK']
        need(len(solvers)==1,'missing or ambiguous solver')
        ik=solvers[0]
        need(ik.target==ctrl and ik.subtarget==p['goal'] and ik.pole_target==ctrl
             and ik.pole_subtarget==p['pole'] and ik.chain_count==2 and ik.use_tail
             and not ik.use_stretch and not ik.mute and ik.influence==1.,'bad IK setup: '+name)
        for key,target in [(p['upper'],'roll.'+p['upper']),(p['lower'],'roll.'+p['lower']),(p['tip'],p['goal'])]:
            need(any(c.type=='COPY_TRANSFORMS' and c.target==ctrl and c.subtarget==target
                     and not c.mute and c.influence==1. and c.owner_space==c.target_space=='WORLD'
                     for c in b[key].constraints),'broken chain output: '+key)
        for h in (p['goal'],p['pole']):
            need(not b[h].bone.use_deform and not any(b[h].lock_location),'handle is locked or deforms the skin')
        caps=[con for con in b[p['goal']].constraints if con.type=='LIMIT_DISTANCE' and con.target==ctrl
              and con.subtarget=='socket.'+p['upper'] and not con.mute and con.influence==1.]
        need({cc.limit_mode for cc in caps}=={'LIMITDIST_INSIDE','LIMITDIST_OUTSIDE'},
             'missing reach limits')
    return True


def check_result(obj,ctrl,rig,preset):
    inspect_handles(ctrl)
    bones=rig.data.bones
    need(set(bones.keys())==set(preset['parents'])|set(preset['guides']),'unexpected bones on export armature')
    for source,dest in preset['bones'].items():
        bone=bones[dest]
        need((bone.parent.name if bone.parent else None)==preset['parents'][dest],'wrong parent: '+dest)
        if bone.use_deform:need(obj.vertex_groups.get(dest) is not None,'missing skin group: '+dest)
        con=rig.pose.bones[dest].constraints
        need(len(con)==1 and con[0].type=='COPY_TRANSFORMS' and con[0].target==ctrl
             and con[0].subtarget==source and not con[0].mute and con[0].influence==1. and
             con[0].owner_space==con[0].target_space=='WORLD','wrong constraint: '+dest)
    for key,decl in preset['guides'].items():
        b=bones[key]
        need(b.parent.name==decl['parent'] and not b.use_deform and not obj.vertex_groups.get(key),'invalid guide')
        if decl['follow']:
            con=rig.pose.bones[key].constraints
            need(len(con)==1 and con[0].target==rig and con[0].subtarget==decl['follow']
                 and not con[0].mute and con[0].type=='COPY_TRANSFORMS','missing guide constraint')
    if preset['profile']=='vrc':
        for side in ['Left','Right']:
            for p,c in [('UpperArm','LowerArm'),('LowerArm','Hand'),('UpperLeg','LowerLeg'),('LowerLeg','Foot')]:
                children=bones[side+p].children
                need(children and children[0].name==side+c,'check first child of '+side+p)
    return True


def apply_profile(obj, ctrl, rig, profile, *, create_ik=False, shapes=None, from_animation=False):
    """A new FK setup can use create_ik=True before creating any animation.
    A posed copy with existing native handles should use the default, preserving all animation channels.
    """
    need(bpy.app.background and all(a in sys.argv for a in ('--offline-mode','--factory-startup','--disable-autoexec')),
         'run in an independent offline process')
    need(ctrl!=rig and rig.type==ctrl.type=='ARMATURE' and obj.type=='MESH','separate controller required')
    need(all(not x.library and not x.data.library and x.data.users==1 for x in (ctrl,rig,obj)),
         'single-user, local copies only')
    need(obj.parent==rig and len(obj.modifiers)==1 and obj.modifiers[0].type=='ARMATURE'
         and obj.modifiers[0].object==rig and not obj.data.shape_keys,'unsupported mesh stack')
    need(not rig.animation_data and not rig.data.animation_data,'preserve existing export animation')
    old=rig.get('daps_export_profile')
    if from_animation:
        need(old=='animation' and not create_ik,'expected DAPS animation master with existing IK')
    else:
        need(not old,'use an unconverted copy')
    parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
    spec=project(profile,list(parents),parents)
    if from_animation:check_result(obj,ctrl,rig,project('animation',list(parents),parents))
    original={v.index:v.name for v in obj.vertex_groups}
    active={b.name for b in rig.data.bones if b.use_deform}
    need(active<=set(original.values()) and all(k in ctrl.data.bones for k in parents),'missing control or group')
    projected=[spec['bones'].get(k,k) for k in original.values()]
    need(len(set(v.casefold() for v in projected))==len(projected) and
         set(spec['guides']).isdisjoint(original.values()),'protected group collision')
    need(all(k==v or v not in parents for k,v in spec['bones'].items()),'rename order conflict')
    if create_ik:
        need(not ctrl.animation_data,'add new controls before animation, keep existing action intact')
        need(all(max(abs(float(x)-float(i==j)) for i,row in enumerate(pb.matrix_basis)
                     for j,x in enumerate(row))<1.e-6 for pb in ctrl.pose.bones),'start from a neutral FK copy')
        plans=add_controls(ctrl,chains(),shapes=shapes)
        # The solver has a different rest axis. Match the original axial roll before binding the output.
        for p in plans:
            for name,solver,twist in zip((p['upper'],p['lower']),p['mechanisms'],p['twists']):
                aim=ctrl.data.bones[name].matrix_local.to_quaternion()
                solved=ctrl.pose.bones[solver].matrix.to_quaternion()
                ctrl.pose.bones[twist].rotation_euler.y=(solved.inverted()@aim).to_swing_twist('Y')[1]
        bpy.context.view_layer.update()
    inspect_handles(ctrl)
    for name,dest in spec['bones'].items():
        if name!=dest:
            bone=rig.data.bones[name];bone.name=dest
            need(bone.name==dest,'renamed bone was suffixed')
    for index,previous in original.items():
        dest=spec['bones'].get(previous,previous)
        group=obj.vertex_groups[index]
        if group.name!=dest:group.name=dest
        need(group.name==dest,'ambiguous vertex group')
    if profile=='ue':
        visible=not rig.hide_get()
        bpy.ops.object.select_all(action='DESELECT')
        rig.hide_set(False);rig.select_set(True);bpy.context.view_layer.objects.active=rig
        bpy.ops.object.mode_set(mode='EDIT')
        edit=rig.data.edit_bones
        try:
            for name,row in spec['guides'].items():
                ref=edit[row['follow'] or spec['root']]
                b=edit.new(name);b.head=ref.head;b.tail=ref.tail;b.roll=ref.roll
                b.use_connect=False;b.parent=edit[row['parent']];b.use_deform=False
        finally:
            bpy.ops.object.mode_set(mode='OBJECT')
        coll=rig.data.collections.new('UE · IK guides')
        for name,row in spec['guides'].items():
            bone=rig.data.bones[name]
            for c in list(bone.collections):c.unassign(bone)
            coll.assign(bone)
            if row['follow']:
                c=rig.pose.bones[name].constraints.new('COPY_TRANSFORMS')
                c.target=rig;c.subtarget=row['follow'];c.owner_space='WORLD';c.target_space='WORLD'
        rig.hide_set(not visible)
    rig['daps_export_profile']=profile
    for item in [obj,ctrl]:
        item['daps_profile']=profile
    bpy.context.view_layer.update()
    check_result(obj,ctrl,rig,spec)
    return spec
