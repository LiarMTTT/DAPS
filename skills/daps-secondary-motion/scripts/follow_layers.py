"""Additive, separately switchable local rotation tracks. No external runtime or scripted expressions."""
import sys
import math
import bpy


def check(ok,text):
    if not ok:raise ValueError(text)


def set_level(controller, name, value):
    key='follow_'+name
    check(key in controller and type(value) in (float,int) and 0.<=value<=1.,'layer strength must be in [0,1]')
    controller[key]=float(value)
    controller.update_tag()
    bpy.context.view_layer.update()


def install(controller, tracks, first, last, display_name='DAPS FOLLOW'):
    """tracks maps layer names to a mapping of target bone name to radians XYZ per frame."""
    check(bpy.app.background and all(x in sys.argv for x in ['--offline-mode','--factory-startup','--disable-autoexec']),
          'use an isolated background process')
    check(controller.type=='ARMATURE' and not controller.library and controller.data.users==1
          and first<last and tracks and not bpy.data.objects.get(display_name),'invalid work copy')
    keys=set()
    for group,items in tracks.items():
        check(group.isidentifier() and group.isascii() and items and 'follow_'+group not in controller,'invalid layer')
        for name,values in items.items():
            check(name not in keys and name in controller.pose.bones and not controller.pose.bones[name].constraints,
                  'missing, reused or constrained control: '+name)
            keys.add(name)
            check(len(values)==last-first+1 and all(len(x)==3 and all(math.isfinite(v) for v in x)for x in values),
                  'bad rotation samples')
            check(all(abs(v)<1e-7 for row in (values[0],values[-1]) for v in row),'nonzero boundary')
    arm=bpy.data.armatures.new(display_name)
    layer=bpy.data.objects.new(display_name,arm)
    bpy.context.scene.collection.objects.link(layer)
    bpy.ops.object.select_all(action='DESELECT')
    layer.select_set(True);bpy.context.view_layer.objects.active=layer
    bpy.ops.object.mode_set(mode='EDIT')
    try:
        for name in sorted(keys):
            b=arm.edit_bones.new(name);b.head=(0.,0.,0.);b.tail=(0.,.1,0.);b.use_deform=False
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')
    for group,by_name in tracks.items():
        key='follow_'+group
        controller[key]=1.
        controller.id_properties_ui(key).update(min=0.,max=1.,soft_min=0.,soft_max=1.,default=1.,
             description='0 = body only, 1 = full '+group+' response')
        for name,values in by_name.items():
            b=layer.pose.bones[name];b.rotation_mode='XYZ'
            for f,values_f in enumerate(values,first):
                b.rotation_euler=values_f;b.keyframe_insert(data_path='rotation_euler',frame=f,group=group)
            c=controller.pose.bones[name].constraints.new('COPY_ROTATION')
            c.name='Follow · '+group;c.target=layer;c.subtarget=name
            c.target_space=c.owner_space='LOCAL';c.mix_mode='AFTER';c.euler_order='XYZ'
            d=c.driver_add('influence').driver;d.type='AVERAGE'
            v=d.variables.new();v.type='SINGLE_PROP';v.targets[0].id=controller
            v.targets[0].data_path='["'+key+'"]'
    act=layer.animation_data.action;act.name=display_name+' · baked';act.use_fake_user=True
    for l in act.layers:
        for s in l.strips:
            for b in s.channelbags:
                for fc in b.fcurves:
                    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    layer.hide_set(True);layer.hide_render=True
    controller.select_set(True);bpy.context.view_layer.objects.active=controller
    bpy.context.view_layer.update()
    return layer
