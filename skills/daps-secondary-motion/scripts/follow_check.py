"""Check the skeleton with all follow layers off, one at a time and together.
Blender background arguments after --: original.blend candidate.blend plan.json output [--contacts observations.json]
"""
import sys
import json
import hashlib
import argparse
from pathlib import Path

import bpy
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'daps-rigging/scripts')]
from follow_contract import need,summarize
from rig_check import mesh_signature


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def read(p):
    return json.loads(p.read_text('utf8'))


def observe(sc,c,d,groups,frames):
    names=[n.name for n in d.data.bones]
    index={k:[names.index(n) for n in group] for k,group in groups.items()}
    need(set(k for k in c.keys() if k.startswith('follow_'))=={'follow_'+k for k in groups},'undeclared switches')
    need(all(c['follow_'+k]==1. for k in groups),'start from the saved all-on state')
    def sample(active):
        for key in groups:c['follow_'+key]=float(key in active)
        c.update_tag();bpy.context.view_layer.update()
        mats=[];tips=[]
        for f in range(1,frames+1):
            sc.frame_set(f)
            dg=bpy.context.evaluated_depsgraph_get()
            ctrl=c.evaluated_get(dg).pose.bones
            b=d.evaluated_get(dg).pose.bones
            for key,parts in groups.items():
                for name in parts:
                    links=[q for q in ctrl[name].constraints if q.type=='COPY_ROTATION' and not q.mute]
                    need(len(links)==1 and links[0].subtarget==name and links[0].influence==float(key in active)
                         and links[0].target and links[0].owner_space==links[0].target_space=='LOCAL'
                         and links[0].mix_mode=='AFTER','bad follow link or switch')
            mats.append(np.asarray([np.asarray(b[n].matrix) for n in names]))
            tips.append([list(b[n].tail) for n in names])
        return np.asarray(mats),np.asarray(tips)
    rest,tips=sample(())
    full,_=sample(groups)
    out={}
    for key,indices in index.items():
        active,new=sample((key,))
        other=sorted(set(range(len(names)))-set(indices))
        need(other,'no reference bones')
        out[key]=[dict(frame=f+1,other=float(abs(active[f,other]-rest[f,other]).max()),
                     combined=float(abs(active[f,indices]-full[f,indices]).max()),
                     delta=(new[f,indices]-tips[f,indices]).tolist()) for f in range(frames)]
    return out


def main():
    need(bpy.app.background and not bpy.data.filepath and all(s in sys.argv for s in
        ('--offline-mode','--factory-startup','--disable-autoexec','--')),'isolated background process required')
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('source','candidate','plan','out'):ap.add_argument(k,type=Path)
    ap.add_argument('--contacts',type=Path)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    plan=read(a.plan)
    need(plan['schema']=='daps.follow.profile.1' and plan['signoff'] is None,'unexpected plan')
    dest=a.out.absolute()
    need(dest==dest.resolve() and not dest.exists(),'fresh folder required')
    def check_files():
        need(a.source.resolve()!=a.candidate.resolve() and digest(a.source)==plan['input_sha256']
             and digest(a.candidate)==plan['candidate_sha256'],'source or candidate changed')
    check_files()
    bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()),load_ui=False,use_scripts=False)
    rest=mesh_signature(bpy.context.scene.objects[plan['object']])
    bpy.ops.wm.open_mainfile(filepath=str(a.candidate.resolve()),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    ob=sc.objects[plan['object']];c=sc.objects[plan['controller']];d=sc.objects[plan['armature']]
    need(c!=d and ob.parent==d and any(m.type=='ARMATURE' and m.object==d for m in ob.modifiers),'wrong skin')
    need(c.animation_data.action.name==plan['action'] and sc.frame_start==1 and sc.frame_end==plan['frames']
         and sc.render.fps/sc.render.fps_base==plan['fps'],'wrong action or time')
    obs=observe(sc,c,d,plan['layers'],plan['frames'])
    contacts={}
    if a.contacts:
        rows=read(a.contacts)
        for tag,v in rows.items():
            need(v['blend']==plan['candidate_sha256'] and v['part']==plan['contact_regions']
                 and v['layers']==tag,'wrong contact observation')
            contacts[tag]=[dict(frame=row['f'],pairs=row['rest']) for row in v['rows']]
    check_files()
    data=dict(plan,schema='daps.follow.samples.1',rest=rest,mesh=mesh_signature(ob),observations=obs,contacts=contacts)
    summary=summarize(data,plan)
    dest.mkdir(parents=True,exist_ok=False)
    files={}
    for name,doc in [('profile.json',plan),('samples.json',data)]:
        with (dest/name).open('x',encoding='utf8',newline='\n')as f:
            json.dump(doc,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        files[name]=digest(dest/name)
    info={k:plan[k] for k in ('input_sha256','candidate_sha256','object')}
    info.update(schema='daps.follow.1',signoff=None,summary=summary,status=summary['status'],files=files)
    with (dest/'report.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(info,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('FOLLOW',summary['status'],summary['layers'],summary['issues'])


if __name__=='__main__':main()
