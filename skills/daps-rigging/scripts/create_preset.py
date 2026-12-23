"""Derive a fresh DAPS IK working file from a neutral FK rig or an animation master.
Blender background arguments after --: input.blend new_directory profile --mesh name [--rest-copy]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from presets import LABELS,need,chains
from apply_profile import apply_profile,check_result
from rig_check import mesh_signature,positions


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=True,use_scripts=False)
    prefs=bpy.context.preferences.filepaths
    prefs.save_version=0;prefs.use_auto_save_temporary_files=False;prefs.file_preview_type='NONE'
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    return sc


def fresh_fk(ctrl,reset):
    need(not ctrl.data.animation_data,'armature data animation requires an adapter')
    history=None
    if ctrl.animation_data:
        a=ctrl.animation_data
        need(reset,'existing FK animation, choose --rest-copy for a separate neutral copy')
        need(a.action and not a.nla_tracks and not a.drivers,'preserve existing NLA and drivers')
        history=a.action.name
        a.action.use_fake_user=True
        ctrl.animation_data_clear()
    if reset:
        for b in ctrl.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    return history


def pose_key(sc,mesh,f):
    sc.frame_set(f)
    return positions(mesh).copy()


def select(ctrl):
    if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    ctrl.hide_set(False);ctrl.select_set(True);bpy.context.view_layer.objects.active=ctrl
    ctrl.show_in_front=True
    bpy.ops.object.mode_set(mode='POSE')
    targets={c[k] for c in chains() for k in ['goal','pole']}
    for coll in ctrl.data.collections:
        coll.is_visible=any(b.name in targets for b in coll.bones)
    for b in ctrl.pose.bones:b.select=(b.name=='IK_hand.L')
    ctrl.data.bones.active=ctrl.data.bones['IK_hand.L']
    bpy.context.view_layer.update()


def derive(source,out,profile,mesh,controller='DAPS CTRL',armature='DAPS DEF',rest_copy=False):
    need(bpy.app.background and not bpy.data.filepath and all(opt in sys.argv for opt in
         ['--factory-startup','--offline-mode','--disable-autoexec']),'isolated background process required')
    dest=out.absolute()
    need(dest==dest.resolve() and not dest.exists(),'fresh directory required')
    source=source.resolve(strict=True)
    need(source.suffix.lower()=='.blend' and profile in LABELS,'expected blend and known profile')
    original=sha(source)
    sc=open_scene(source)
    def objects(sc):
        return sc.objects[mesh],sc.objects[controller],sc.objects[armature]
    obj,ctrl,rig=objects(sc)
    if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    old=rig.get('daps_export_profile')
    need(old in (None,'animation'),'derive from a DAPS animation master or unconverted DAPS FK copy')
    need(not old or not rest_copy,'--rest-copy only applies to FK')
    new=not old and not any(c['goal'] in ctrl.data.bones for c in chains())
    need(new or not rest_copy,'never reset an existing IK action')
    history=fresh_fk(ctrl,rest_copy) if new else None
    original_mesh=mesh_signature(obj)
    frame=sc.frame_current
    action=ctrl.animation_data.action.name if ctrl.animation_data and ctrl.animation_data.action else None
    tests=sorted({sc.frame_start,frame,(sc.frame_start+sc.frame_end)//2,sc.frame_end}) if action else [frame]
    samples={i:pose_key(sc,obj,i) for i in tests}
    sc.frame_set(frame)
    shapes={k:bpy.data.objects.get(v) for k,v in [('goal','DAPS ball'),('pole','DAPS diamond')]}
    if not all(shapes.values()):shapes=None
    spec=apply_profile(obj,ctrl,rig,profile,create_ik=new,shapes=shapes,from_animation=bool(old))
    def compare(sc,ob,ctrl,rig):
        check_result(ob,ctrl,rig,spec)
        need(mesh_signature(ob)==original_mesh,'rest mesh changed')
        if history:need(bpy.data.actions.get(history) is not None,'original action missing')
        if action:need(ctrl.animation_data.action.name==action,'changed action')
        maximum=max(float(np.linalg.norm(pose_key(sc,ob,i)-pts,axis=1).max()) for i,pts in samples.items())
        sc.frame_set(frame)
        need(maximum<=(.0001 if new else .000002),'unexpected pose drift '+str(maximum))
        return maximum
    compare(sc,obj,ctrl,rig)
    rig.hide_set(True)
    select(ctrl)
    doc=bpy.data.texts.new('00 · DAPS IK · '+profile)
    doc.write(LABELS[profile]+'\nUse G on IK_hand / IK_foot, R for orientation, G on Pole_elbow / Pole_knee.\n'
              'The neutral copy keeps any old FK action for reference. Play that action in its original file.\n')
    for area in bpy.context.screen.areas if bpy.context.screen else ():
        if area.type=='TEXT_EDITOR':area.spaces.active.text=doc
    dest.mkdir(parents=True,exist_ok=False)
    target=dest/(profile+'.blend')
    need(bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=True,check_existing=True)=={'FINISHED'},
         'save failed')
    sc=open_scene(target)
    diff=compare(sc,*objects(sc))
    need(sha(source)==original,'source changed during conversion')
    spec.update(source_sha256=original,candidate_sha256=sha(target),object=mesh,controller=controller,armature=armature,
                action=action,archived_fk=history,frames=sc.frame_end-sc.frame_start+1,
                fps=sc.render.fps/sc.render.fps_base,checked_frames=tests,probe_delta=diff)
    with (dest/'profile.json').open('x',encoding='utf8',newline='\n')as f:
        json.dump(spec,f,indent=2,ensure_ascii=False,allow_nan=False)
    return spec


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path);cli.add_argument('out',type=Path)
    cli.add_argument('profile',choices=list(LABELS))
    cli.add_argument('--mesh',required=True)
    cli.add_argument('--controller',default='DAPS CTRL');cli.add_argument('--armature',default='DAPS DEF')
    cli.add_argument('--rest-copy',action='store_true',help='detach only a simple FK action in the new neutral copy')
    result=derive(**vars(cli.parse_args(sys.argv[sys.argv.index('--')+1:])))
    print('PROFILE',result['profile'],result['checked_frames'],result['probe_delta'],result['archived_fk'])
