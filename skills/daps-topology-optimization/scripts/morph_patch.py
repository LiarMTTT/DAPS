"""Isolated proof of a removable four-triangle center under simple relative keys.

Only emits a new sample object in its own file. Never saves the user's scene.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from optimize import blockers, candidates, digest, ids, mesh_snapshot, open_object, protected_regions, require, write

RULE="relative_fan.1"


def snapshot(obj):
    keys=obj.data.shape_keys
    return [dict(name=k.name, minimum=k.slider_min, maximum=k.slider_max, value=k.value,
                 coordinates=[tuple(p.co) for p in k.data]) for k in keys.key_blocks]


def eligibility(obj,faces,region,locks):
    reasons=[r for r in blockers(obj,faces,locks,region) if r!='shape keys']
    k=obj.data.shape_keys
    if not k or len(k.key_blocks)<2:
        return sorted(set(reasons+["need a nonempty relative key set"]))
    if not k.use_relative or k.animation_data or k.library or k.keys():
        reasons.append("absolute, driven, custom or linked shape system")
    for b in k.key_blocks:
        if (b.relative_key!=k.reference_key or b.vertex_group or b.mute or not b.slider_min<=b.value<=b.slider_max or
                b.interpolation!='KEY_LINEAR' or not b.slider_min<=0<=b.slider_max):
            reasons.append("unsupported relative key settings: "+b.name)
    if obj.mode!='OBJECT' or obj.show_only_shape_key or obj.data.keys() or obj.keys():
        reasons.append("object context or custom properties")
    return sorted(set(reasons))


def proof(action, keys):
    """A uniform affine patch stays planar under linear superposition.

    Bound the orientation change using the triangle inequality over the entire
    Cartesian product of slider intervals, not just a few sampled keys.
    """
    a,b,c,d=action['replacement'][0]
    center=action['vertex']
    def points(k):
        return [Vector(k['coordinates'][i]) for i in (a,b,c,d,center)]
    p,q,r,s,m=points(keys[0])
    u,v=q-p,s-p
    length=max(u.length,v.length)
    area=u.cross(v).length
    if not length or area<1e-8*length*length:
        return None,'degenerate base'
    eps=length*1e-6
    residual=0.
    du=dv=0.
    base_error=0.
    for i,k in enumerate(keys):
        a1,b1,c1,d1,center1=points(k)
        weight=max(abs(k['minimum']),abs(k['maximum'])) if i else 1.
        err=max((center1-(a1+c1)*.5).length,(center1-(b1+d1)*.5).length)
        if not math.isfinite(err) or err>eps:
            return None,'center or boundary carries detail: '+k['name']
        base_error=base_error if i else err
        residual+=(err+base_error if i else err)*weight
        du+=(b1-a1-u).length*weight
        dv+=(d1-a1-v).length*weight
    # Include worst-case residual in the boundary and center. Exclude nearly
    # folding patches even if the terminal positions happen to look fine.
    error=4*residual
    change=(du+error)*v.length+(dv+error)*u.length+(du+error)*(dv+error)
    if not math.isfinite(change) or residual>eps or change>=area*.95:
        return None,'combined deformation not bounded'
    return dict(residual_bound=residual,epsilon=eps,area_margin=1.-change/area,
                tested_keys=[k['name'] for k in keys[1:]]),None


def propose(source_hash,obj,region,locks):
    xyz,faces,edges=mesh_snapshot(obj)
    require(len(region)==4 and all(0<=i<len(faces) for i in region) and
            all(0<=i<len(xyz) for i in locks),'specify exactly four original faces and valid locks')
    reasons=eligibility(obj,faces,region,locks)
    actions=[]
    if not reasons:
        keys=snapshot(obj)
        require(keys[0]['coordinates']==xyz,'mesh differs from Basis')
        for a in candidates(xyz,faces,edges,region,locks,1e-6,5.):
            if (a['kind']!='dissolve_flat_center' or len(a['replacement'][0])!=4
                    or sorted(a['faces'])!=region):
                continue
            evidence,warning=proof(a,keys)
            if warning:
                reasons.append(warning)
            else:
                a.update(proof=evidence,reason='redundant center on a bounded affine relative-key patch')
                actions.append(a)
    return dict(schema='daps.topology.1',operation='plan',method=RULE,
                input_sha256=source_hash,object=obj.name,region_faces=region,
                locked_vertices=locks,actions=actions,blocked=reasons)


def sample(obj,action,folder):
    xyz,faces,_=mesh_snapshot(obj)
    name=obj.name
    MW=obj.matrix_world.copy()
    data=snapshot(obj)
    v=action['vertex']
    keep=[i for i in range(len(xyz)) if i!=v]
    remap={j:i for i,j in enumerate(keep)}
    old_triangles=len(obj.data.loop_triangles)
    replaced=set(action['faces'])
    target=[tuple(remap[j] for j in f) for i,f in enumerate(faces) if i not in replaced]
    target.append(tuple(remap[j] for j in action['replacement'][0]))
    for k in data:
        k['coordinates']=[k['coordinates'][i] for i in keep]
    # A new datablock in a clean scene avoids silently severing outside references.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh=bpy.data.meshes.new(name+'_sample')
    mesh.from_pydata([xyz[i] for i in keep],[],target)
    mesh.update(calc_edges=True)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    ob.matrix_world=MW
    for k in data:
        block=ob.shape_key_add(name=k['name'],from_mix=False)
        block.slider_min=k['minimum']
        block.slider_max=k['maximum']
        block.value=k['value']
        for p,co in zip(block.data,k['coordinates']):
            p.co=co
    bpy.context.view_layer.update()
    path=folder/'candidate.blend'
    require(not path.exists(),'output already exists')
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),check_existing=False,compress=True)
    checked=open_object(path,name)
    require(snapshot(checked)==data,'retained key data changed on reopen')
    pts,actual,_=mesh_snapshot(checked)
    require(pts==[xyz[i] for i in keep] and actual==target,'reopened geometry changed')
    require(all(abs(a-b)<1e-5 for r,t in zip(checked.matrix_world,MW) for a,b in zip(r,t)),
            'reopened transform changed')
    after=len(checked.data.loop_triangles)
    require(old_triangles-after==2,'unexpected triangle count')
    return dict(reopened_object=name,changed_faces=sorted(replaced),dropped_vertices=[v],
                source_vertex_for_candidate=keep,triangle_budget_before=old_triangles,
                triangle_budget_after=after,proof=action['proof'],sample_only=True,
                candidate_sha256=digest(path),retained_keys=[k['name'] for k in data],
                downstream_recheck=['shape interpolation','shading','manual anchors','host actions'])

def main():
    require(bpy.app.background and not bpy.data.filepath and '--factory-startup' in sys.argv
            and '--disable-autoexec' in sys.argv, 'new isolated background process only')
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='mode',required=True)
    for mode in ('plan','trial'):
        p=sub.add_parser(mode)
        p.add_argument('source',type=Path)
        p.add_argument('out',type=Path)
        p.add_argument('--protect-brief',type=Path)
        if mode=='plan':
            p.add_argument('--object',required=True)
            p.add_argument('--faces',required=True)
            p.add_argument('--lock-vertices')
        else:
            p.add_argument('--plan',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    src=args.source.resolve(strict=True)
    out=args.out.resolve()
    require(not out.exists(),'choose a new output folder')
    sha=digest(src)
    if args.mode=='plan':
        object_name=args.object
        region=ids(args.faces,'faces')
        locks=ids(args.lock_vertices,'locks') if args.lock_vertices else []
    else:
        reviewed=json.loads(args.plan.read_text('utf-8-sig'))
        require(reviewed.get('reviewed') is True and reviewed.get('method')==RULE and
                reviewed.get('input_sha256')==sha,'requires an explicitly reviewed plan for this version')
        object_name=reviewed['object']
        region=reviewed['region_faces']
        locks=reviewed['locked_vertices']
        for index_list in (region,locks):
            require(isinstance(index_list,list) and all(type(i) is int for i in index_list)
                    and sorted(set(index_list))==index_list,'invalid index list')
    require(isinstance(object_name,str) and object_name.strip(),'missing mesh name')
    obj=open_object(src,object_name)
    locks,protected=protected_regions(args.protect_brief,sha,obj,locks)
    plan=propose(sha,obj,region,locks)
    plan['protected_regions']=protected
    out.mkdir(parents=True,exist_ok=False)
    if args.mode=='plan':
        write(out/'plan.json',plan)
        status='blocked' if plan['blocked'] else ('needs_review' if plan['actions'] else 'no_safe_candidate')
        summary=dict(blocked=plan['blocked'],candidate_actions=len(plan['actions']))
    else:
        require(all(reviewed.get(k)==v for k,v in plan.items()) and len(plan['actions'])==1 and
                reviewed.get('approved_action_ids')==[plan['actions'][0]['id']],'blocked or altered plan')
        changes=sample(obj,plan['actions'][0],out)
        changes.update(plan_sha256=digest(args.plan),region_faces=region,protected_regions=protected)
        write(out/'changes.json',changes)
        summary={k:changes[k] for k in ('changed_faces','triangle_budget_before','triangle_budget_after','downstream_recheck')}
        status='candidate_ready'
    require(digest(src)==sha,'source changed')
    files={p.name:digest(p) for p in out.iterdir() if p.is_file()}
    write(out/'report.json',dict(schema='daps.topology.1',method=RULE,operation=args.mode,
          input_sha256=sha,object=object_name,region_faces=region,status=status,
          signoff=None,files=files,sample_only=True,**summary))
    print('DAPS key patch',args.mode,status,summary)

if __name__=='__main__':
    main()
