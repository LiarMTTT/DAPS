"""Compare two explicitly mapped, skinned versions differing only inside split quads.

Run in a new background process. No .blend writes or inference from nearest vertices.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pose_contract import need, summarize
import bpy
import numpy as np


def fingerprint(value):
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True)
    return sha256(raw.encode()).hexdigest()


def digest(p):
    with p.open('rb') as f:
        return __import__('hashlib').file_digest(f,'sha256').hexdigest()


def array(group,prop='value',w=1,dtype='<i4'):
    data=np.empty(len(group)*w,dtype=dtype)
    group.foreach_get(prop,data)
    return data.reshape(-1,w) if w!=1 else data


def indices(mesh,key,domain):
    att=mesh.attributes.get(key)
    need(att and att.domain==domain and att.data_type=='INT','explicit '+key+' integer mapping required')
    return array(att.data)


def matrix(mat):
    return [list(row) for row in mat]


def cycle(indices):
    k=indices.index(min(indices))
    return tuple(indices[k:]+indices[:k])


def trace(data, obj, vertex, parent, patches):
    """Only the unmarked common diagonal may change. Compare full oriented outer rings."""
    need(len(data.uv_layers)>0,'at least one UV layer required')
    layers=[(k.name,array(k.uv,'vector',2,'<f4'),array(k.pin,dtype=bool) if len(k.pin) else None)
            for k in data.uv_layers]
    need(all(np.isfinite(uv).all() for _,uv,_ in layers),'nonfinite UVs')
    uvsets={p:{} for p in patches}
    patch={p:[] for p in patches}
    sides={p:[] for p in patches}
    outside={}
    incident=Counter()
    def corner(i):
        return tuple((float(uv[i,0]),float(uv[i,1]),bool(pin[i]) if pin is not None else False)
                     for _,uv,pin in layers)
    for face,source in zip(data.polygons,parent):
        source=int(source)
        ids=[int(vertex[v]) for v in face.vertices]
        need(len(set(ids))==len(ids) and min(ids)>=0 and source>=0,'degenerate face mapping')
        incident.update(tuple(sorted(pair)) for pair in zip(ids,ids[1:]+ids[:1]))
        label=(face.material_index,face.use_smooth)
        corners={v:corner(i) for v,i in zip(ids,face.loop_indices)}
        if source not in patch:
            need(source not in outside,'only the selected parent faces may have multiple children')
            outside[source]=(cycle(ids),label,corners)
            continue
        need(len(ids)==3,'selected parent must contain exactly two triangles')
        for v,item in corners.items():
            need(uvsets[source].setdefault(v,(label,item))==(label,item),'UV or material split inside patch')
        patch[source].append(ids)
        sides[source].extend(zip(ids,ids[1:]+ids[:1]))
    diagonals={}
    perimeter={}
    for p in patches:
        need(len(patch[p])==2 and len(uvsets[p])==4,'incomplete two-triangle patch')
        common=set(patch[p][0])&set(patch[p][1])
        diag=tuple(sorted(common))
        need(len(diag)==2 and diag in sides[p] and diag[::-1] in sides[p],'inconsistent winding')
        need(incident[diag]==2,'diagonal shared with another patch or outside face')
        diagonals[p]=diag
        perimeter[p]=sorted(edge for edge in sides[p] if tuple(sorted(edge))!=diag)
        need(len(set(perimeter[p]))==4,'invalid patch boundary')
        for layer in range(len(layers)):
            signs=[]
            for tri in patch[p]:
                a,b,c=[np.array(uvsets[p][v][1][layer][:2]) for v in tri]
                signs.append(np.linalg.det(np.stack((b-a,c-a))))
            need(signs[0]*signs[1]>0,'degenerate or folded UV patch')
    keep=[]
    hidden=set(diagonals.values())
    for edge in data.edges:
        pair=tuple(sorted(int(vertex[i]) for i in edge.vertices))
        if pair in hidden:
            need(not edge.use_seam and not edge.use_edge_sharp,'do not rotate seam or sharp feature edges')
            hidden.remove(pair)
        else:
            keep.append((pair,edge.use_seam,edge.use_edge_sharp))
    need(not hidden,'missing patch diagonals')
    records=[outside,uvsets,perimeter,sorted(keep),[slot.name for slot in obj.material_slots],
             [k for k,_,_ in layers],data.uv_layers.active_index]
    return patch,diagonals,fingerprint(records)


def pose_data(obj,patches):
    data=obj.data
    need(not data.shape_keys,'shape keys require a separate key comparison')
    need(obj.mode=='OBJECT' and len(obj.modifiers)==1,'expected one Armature modifier')
    mod=obj.modifiers[0]
    rig=mod.object if mod.type=='ARMATURE' else None
    need(rig and rig.type=='ARMATURE' and mod.show_viewport and mod.show_render and
         mod.use_vertex_groups and not mod.use_bone_envelopes and not mod.vertex_group and
         rig.data.pose_position=='POSE','unsupported armature configuration')
    need(rig.animation_data and rig.animation_data.action,'missing active armature action')
    vertex=indices(data,'daps_vertex','POINT')
    need(np.array_equal(np.sort(vertex),np.arange(len(vertex))),'vertex map must be bijective')
    parent=indices(data,'daps_face','FACE')
    patch,diagonal,topology=trace(data,obj,vertex,parent,patches)
    bind={v.name for v in rig.data.bones if v.use_deform}
    weights=[]
    for point in data.vertices:
        influences=sorted((obj.vertex_groups[g.group].name,g.weight) for g in point.groups)
        total=sum(value for name,value in influences if name in bind)
        need(abs(total-1)<1e-5,'unbound vertex or unnormalized weights')
        weights.append((int(vertex[point.index]),influences))
    bones=sorted((b.name,b.parent.name if b.parent else None,matrix(b.matrix_local),b.length,b.use_deform)
                 for b in rig.data.bones)
    order=np.argsort(vertex)
    xyz=array(data.vertices,'co',3,'<f4')[order].astype(float)
    need(np.isfinite(xyz).all(),'nonfinite base mesh')
    proof=fingerprint([topology,sorted(weights),bones,xyz.tolist(),mod.use_deform_preserve_volume])
    return rig,order,xyz,patch,diagonal,proof


def measurements(base,current,patch):
    rows=[]
    for p,pair in patch.items():
        tri=np.asarray(pair)
        def frame(x):
            a,b,c=x[tri].transpose(1,0,2)
            u,v=b-a,c-a
            area=np.cross(u,v)
            length=np.linalg.norm(u,axis=1)
            h=np.linalg.norm(area,axis=1)
            need(min(length)>0 and min(h)>0,'collapsed triangles')
            n=area/h[:,None]
            return length,(u*v).sum(1)/length,h/length,n
        m,h,z,_=frame(base)
        n,g,r,normal=frame(current)
        a=n/m
        b=(g-a*h)/z
        d=r/z
        major=(np.hypot(a+d,b)+np.hypot(a-d,b))*.5
        minor=a*d/major
        angle=np.degrees(np.arctan2(np.linalg.norm(np.cross(normal[0],normal[1])),normal[0]@normal[1]))
        rows.append(dict(parent=p,fold=float(angle),min_stretch=float(min(minor)),max_stretch=float(max(major))))
    return rows


def evaluate(obj,rig,order,f):
    bpy.context.scene.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    ob=obj.evaluated_get(dg)
    arm=rig.evaluated_get(dg)
    mesh=ob.data
    need(len(mesh.vertices)==len(order),'evaluated topology changed')
    m=np.array(ob.matrix_world)
    need(np.allclose(m[:3,:3].T@m[:3,:3],np.eye(3),atol=1e-6,rtol=0)
         and np.linalg.det(m[:3,:3])>0,'unit object transform required')
    coords=array(mesh.vertices,'co',3,'<f4')[order]
    world=coords@m[:3,:3].T+m[:3,3]
    signature=fingerprint([matrix(arm.matrix_world),m.tolist(),sorted(
        (b.name,matrix(b.matrix)) for b in arm.pose.bones)])
    need(np.isfinite(world).all(),'nonfinite evaluated position')
    return world,signature


def compare(source,candidate,name,patches,tolerance,watch):
    snapshots=[]
    rows=[]
    before=None
    reset={}
    sources=[digest(p) for p in (source,candidate)]
    need(sources[0]!=sources[1],'supply two different .blend files')
    for which,p in zip(('before','after'),(source,candidate)):
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        scene=bpy.context.scene
        ob=scene.objects.get(name)
        need(ob and ob.type=='MESH','mesh missing in scene')
        clock=(scene.frame_start,scene.frame_end,scene.render.fps/scene.render.fps_base)
        first,last,fps=clock
        need(last-first>=2 and (last-first+1)*len(ob.data.vertices)<=20000000,
             'use a shorter comparison segment')
        scene.frame_set(first)
        rig,order,xyz,patch,diagonal,protected=pose_data(ob,patches)
        binding=(clock,len(xyz),protected)
        if which=='before':
            before=binding
            old=diagonal
        else:
            need(binding==before,'timeline, coordinates, weights, rig, UV, features or external faces changed')
            need(all(old[p]!=diagonal[p] for p in patches),'expected alternate diagonals for specified faces')
        # Rigid scene or root animation alone cannot exercise the selected diagonals.
        indices=np.array([sorted(set(pair[0]+pair[1])) for pair in patch.values()])
        ia,ib=np.triu_indices(4,1)
        maximum_motion=0.
        for i,f in enumerate(range(first,last+1)):
            coords,bones=evaluate(ob,rig,order,f)
            if not i:
                neutral=coords.copy()
            moved=float(np.linalg.norm(coords-neutral,axis=1).max())
            spans=np.linalg.norm(coords[indices[:,ia]]-coords[indices[:,ib]],axis=-1)
            if not i:
                rest_spans=spans
            maximum_motion=max(maximum_motion,float(np.abs(spans-rest_spans).max()))
            if which=='before':
                snapshots.append((coords,bones))
                rows.append(dict(frame=f,before=measurements(xyz,coords,patch)))
            else:
                ref,signature=snapshots[i]
                need(signature==bones,'different poses at frame '+str(f))
                delta=float(np.linalg.norm(coords-ref,axis=1).max())
                need(delta<=tolerance,'mapped vertices moved between versions at frame '+str(f))
                rows[i].update(after=measurements(xyz,coords,patch),max_point_delta=delta)
        need(maximum_motion>tolerance,'no observable local deformation in the selected clip')
        reset[which]=moved
    need(sources==[digest(p) for p in (source,candidate)],'input changed during comparison')
    return dict(schema='daps.pose.samples.1',object=name,first=first,last=last,fps=fps,vertices=len(xyz),
                input_sha256=sources[0],candidate_sha256=sources[1],protected_sha256=protected,
                position_tolerance=tolerance,max_point_delta=max(r['max_point_delta'] for r in rows),
                watch_degrees=watch,mapping=[dict(parent=p,before=list(old[p]),after=list(diagonal[p]))
                                              for p in patches],frames=rows,reset=reset,signoff=None)


def main():
    need(bpy.app.background and not bpy.data.filepath and '--' in sys.argv and
         all(k in sys.argv for k in ['--factory-startup','--disable-autoexec','--offline-mode']),
         'use a fresh offline factory-startup background process with autoexec disabled')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('candidate',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--object',required=True)
    ap.add_argument('--parents',required=True,help='explicit daps_face parent IDs, comma-separated')
    ap.add_argument('--watch-degrees',required=True,type=float,help='inspection marker, not an approval threshold')
    ap.add_argument('--position-tolerance',type=float,default=1e-6)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    ids=[int(v) for v in args.parents.split(',')]
    need(ids and len(set(ids))==len(ids) and min(ids)>=0,'empty, repeated or negative parent')
    need(0<args.watch_degrees<180 and 0<=args.position_tolerance<=.001,'invalid limits')
    source,candidate=[p.resolve(strict=True) for p in (args.source,args.candidate)]
    need(all(p.suffix.lower()=='.blend' for p in (source,candidate)),'two saved Blender versions required')
    folder=args.out.absolute()
    need(not folder.exists() and folder.resolve()==folder,'choose a new real output directory')
    result=compare(source,candidate,args.object,sorted(ids),args.position_tolerance,args.watch_degrees)
    summary=summarize(result)
    folder.mkdir(parents=True,exist_ok=False)
    samples=folder/'samples.json'
    with samples.open('x',encoding='utf8') as f:
        json.dump(result,f,ensure_ascii=False,allow_nan=False,indent=2)
    report=dict(schema='daps.pose-pair.1',object=args.object,input_sha256=result['input_sha256'],
                candidate_sha256=result['candidate_sha256'],files={samples.name:digest(samples)},
                summary=summary,status=summary['status'],signoff=None)
    with (folder/'report.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,allow_nan=False,indent=2)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    main()
