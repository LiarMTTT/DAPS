"""Read two saved Blender files in an isolated process and compare native IK curves with linear timing.
Usage after --: source.blend candidate.blend profile.json out
"""
import argparse
import json
import sys
import math
from pathlib import Path
sys.dont_write_bytecode=True
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'daps-rigging/scripts')]
from rig_check import mesh_signature,positions
from apply_profile import check_result
from presets import chains
from motion_contract import need,digest,summarize,number


def open_copy(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    return bpy.context.scene


def fcurves(action):
    return [fc for l in action.layers for s in l.strips for bag in s.channelbags for fc in bag.fcurves]


def inspect(source,candidate,profile):
    spec=profile['preset']
    need(profile['schema']=='daps.motion.profile.1' and spec['signoff'] is None and profile['signoff'] is None,
         'expected unsigned motion plan')
    need(source!=candidate and digest(source)==spec['source_sha256'] and digest(candidate)==spec['candidate_sha256'],
         'wrong file generation')
    need(spec['profile']=='animation' and spec['controls']==chains(),'use the authoring armature')
    obj=spec['object']
    s=open_copy(source)
    a=s.objects[obj]
    rest=mesh_signature(a)
    def weight_rows(mesh):
        labels=[g.name for g in mesh.vertex_groups]
        return [{labels[g.group]:float(g.weight) for g in v.groups if g.weight>0}for v in mesh.data.vertices]
    weights=weight_rows(a)
    scene=open_copy(candidate)
    ob=scene.objects[obj];ctrl=scene.objects[spec['controller']];rig=scene.objects[spec['armature']]
    check_result(ob,ctrl,rig,spec)
    signature=mesh_signature(ob)
    need(signature==rest,'rest mesh or UV differs')
    updated=weight_rows(ob)
    changed=[i for i,(v,w) in enumerate(zip(weights,updated)) if v!=w]
    need(changed==profile['weight_changes'],'unexpected weight change')
    n=len(ob.data.vertices)
    need(len(weights)==len(updated)==n,'point mapping differs')
    groups={b.name for b in rig.data.bones if b.use_deform}
    need(all(set(row)<=groups and abs(sum(row.values())-1)<1e-5 and
             0<len(row)<=profile['influence_cap'] for row in updated),'invalid skin')
    sole=profile['support']
    need(sole and len(set(sole))==len(sole) and all(type(i)is int and 0<=i<n for i in sole),'bad support set')
    need(number(profile['floor']),'bad ground')
    last=scene.frame_end
    hz=scene.render.fps/scene.render.fps_base
    need(scene.frame_start==1 and last==spec['frames'] and hz==spec['fps'],'changed timeline')
    action=ctrl.animation_data.action
    need(action.name==spec['action'] and not ctrl.animation_data.nla_tracks,'missing isolated action')
    tracks=fcurves(action)
    goal=ctrl.pose.bones['IK_hand.L'].path_from_id('location')
    points=[fc for fc in tracks if fc.data_path==goal]
    need(len(points)==3,'missing wrist channels')
    knots=sorted({int(k.co[0]) for fc in points for k in fc.keyframe_points})
    need(all(float(k.co[0]).is_integer() for fc in points for k in fc.keyframe_points),'fractional goal key')
    counts=sum(len(fc.keyframe_points) for fc in tracks)
    bezier=sum(all(k.interpolation=='BEZIER' for k in fc.keyframe_points) for fc in tracks)
    rows=[]
    mapping=spec['bones']
    ref={k:rig.data.bones[k].matrix_local.inverted() for k in ['head','chest']}
    for i in range(1,last+1):
        scene.frame_set(i)
        v=positions(ob)
        if i==1:initial=v.copy()
        dg=bpy.context.evaluated_depsgraph_get()
        ct=ctrl.evaluated_get(dg).pose.bones
        df=rig.evaluated_get(dg).pose.bones
        diff=max(float(np.abs(np.asarray(ct[a].matrix)-np.asarray(df[b].matrix)).max()) for a,b in mapping.items())
        delta=np.linalg.norm(v-initial,axis=1)
        item={}
        for chain in spec['controls']:
            a,b,end=[ct[chain[k]] for k in ('upper','lower','tip')]
            item[end.name]=dict(root=list(a.head),joint=list(b.head),end=list(b.tail),actual=list(df[end.name].head),
                                lengths=[a.bone.length,b.bone.length],target=list(ct[chain['goal']].head),
                                pole=list(ct[chain['pole']].head))
        def rotation(key):
            r=df[key].matrix@ref[key]
            return math.degrees(math.atan2(r[1][0],r[0][0]))
        rows.append(dict(frame=i,motion=float(delta.max()),support=float(delta[sole].max()),
                         floor=max(0.,profile['floor']-float(v[sole,2].min())),driver_error=diff,chains=item,
                         head=rotation('head'),chest=rotation('chest')))
    # Mutate only in the throwaway process. The same keys are re-evaluated with linear interpolation.
    for fc in tracks:
        for key in fc.keyframe_points:key.interpolation='LINEAR'
        fc.update()
    action.update_tag()
    for row in rows:
        scene.frame_set(row['frame'])
        row['linear']=list(ctrl.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones['IK_hand.L'].head)
    return dict(schema='daps.motion.samples.1',input_sha256=digest(source),candidate_sha256=digest(candidate),
                support=sole,floor=profile['floor'],influence_cap=profile['influence_cap'],
                max_influences=max(map(len,updated)),controller=ctrl.name,armature=rig.name,action=action.name,
                rest=rest,mesh=signature,weight_changes=changed,object=obj,vertex_count=n,channels=len(tracks),
                bezier_channels=bezier,native_keys=counts,knots=knots,samples=rows,fps=hz,
                tolerance=profile['tolerance'],solver_tolerance=profile['solver_tolerance'],signoff=None)


def main():
    need(bpy.app.background and not bpy.data.filepath and all(x in sys.argv for x in
         ('--factory-startup','--offline-mode','--disable-autoexec','--')),'separate offline process required')
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('source','candidate','profile','out'):ap.add_argument(key,type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    dest=args.out.absolute()
    need(dest.resolve()==dest and not dest.exists(),'fresh output folder required')
    profile=json.loads(args.profile.read_text('utf8'))
    samples=inspect(args.source.resolve(strict=True),args.candidate.resolve(strict=True),profile)
    spec=profile['preset']
    need(samples['input_sha256']==spec['source_sha256'] and samples['candidate_sha256']==spec['candidate_sha256'],
         'inputs changed during sampling')
    summary=summarize(samples,profile)
    dest.mkdir(parents=True,exist_ok=False)
    files={}
    for name,doc in [('profile.json',profile),('samples.json',samples)]:
        with (dest/name).open('x',encoding='utf8',newline='\n') as fp:
            json.dump(doc,fp,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        files[name]=digest(dest/name)
    info={k:samples[k] for k in ('input_sha256','candidate_sha256','object')}
    info.update(schema='daps.motion.1',signoff=None,summary=summary,status=summary['status'],files=files)
    with (dest/'report.json').open('x',encoding='utf8',newline='\n') as fp:
        json.dump(info,fp,ensure_ascii=False,allow_nan=False,indent=2)
    print('MOTION',json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()
