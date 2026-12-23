"""Plan conservative local edits. The caller decides which proposals to retain."""
from collections import defaultdict
import math

import bpy
import numpy as np

from .analyze import Data, TYPES, need, scan, signature

ACTIONS=('diagonal','flip','split_fan','drop_duplicate','drop_wire','drop_point')
PLAIN={'position','.edge_verts','.corner_vert','.corner_edge','.select_vert','.select_edge','.select_poly',
       'sharp_face','sharp_edge','uv_seam','material_index'}


def limits(obj, topology):
    m=obj.data
    issues=[]
    if obj.library or m.library or m.users!=1 or obj.parent or obj.constraints or obj.modifiers:
        issues.append('有引用、共享网格、父级、约束或修改器')
    if obj.vertex_groups or m.shape_keys or obj.animation_data or m.animation_data or m.has_custom_normals:
        issues.append('存在权重、形态键、动画或自定义法线')
    if not np.isfinite(np.array(obj.matrix_world)).all() or np.linalg.det(np.array(obj.matrix_world)[:3,:3])<=0:
        issues.append('负缩放、奇异或非有限变换')
    if any(s.link!='DATA' or not s.material for s in obj.material_slots):
        issues.append('对象级材质或空材质槽')
    if topology and (len(m.uv_layers) or any(a.name not in PLAIN for a in m.attributes) or m.keys()):
        issues.append('有 UV、附加属性或自定义数据，禁止自动改拓扑')
    return issues


def fan_parts(d,v):
    remaining=d.incident[v].copy()
    graph=defaultdict(set)
    for f in remaining:
        for e in d.face_edges[f]:
            if v in d.edges[e]:
                graph[f].update(r[0] for r in d.links[e])
    parts=[]
    while remaining:
        todo=[remaining.pop()]
        ids=[]
        while todo:
            f=todo.pop()
            ids.append(f)
            for g in graph[f]:
                if g in remaining:
                    remaining.remove(g)
                    todo.append(g)
        parts.append(sorted(ids))
    return sorted(parts,key=lambda x:(-len(x),x[0]))


def rotations(d):
    """For a collinear triangle, split its sound neighbor through the middle vertex."""
    if not len(d.tri):
        return []
    bad=np.flatnonzero(d.area<=d.area_epsilon)
    if not len(bad):
        return []
    lookup=defaultdict(list)
    for j,(a,b,c) in enumerate(d.tri.tolist()):
        for u,v,w in [(a,b,c),(b,c,a),(c,a,b)]:
            lookup[(min(u,v),max(u,v))].append((j,u,v,w))
    result=[]
    occupied=set()
    for idx in bad:
        i=int(idx)
        p=d.tri[i]
        x=d.world[p]
        a,b,c=map(int,np.roll(p,-int(np.argmax(np.linalg.norm(x-np.roll(x,-1,axis=0),axis=1)))))
        key=(min(a,b),max(a,b))
        if len(lookup[key])!=2:
            continue
        other=[row for row in lookup[key] if row[1:3]==(b,a) and row[0]!=i]
        if len(other)!=1:
            continue
        j,_,_,v=other[0]
        if len({a,b,c,v})!=4 or d.area[j]<=d.area_epsilon:
            continue
        f,g=map(int,d.pid[[i,j]])
        if d.slots[f]!=d.slots[g] or d.smooth[f]!=d.smooth[g] or {f,g}&occupied:
            continue
        if (min(c,v),max(c,v)) in lookup:
            continue
        edge=d.edge_lookup.get(key)
        if edge is not None and (d.degree[edge]!=2 or d.seams[edge] or d.sharp[edge]):
            continue
        triangles=[[a,v,c],[c,v,b]]
        pts=d.world[triangles]
        vectors=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
        areas=np.linalg.norm(vectors,axis=1)*.5
        if min(areas)<=max(100*d.area_epsilon,d.area[j]*1.e-5):
            continue
        if np.min((vectors@d.normals[j])/(2*areas))<.999999 or abs(areas.sum()-d.area[j])>d.scale**2*1e-11:
            continue
        affected=sorted({f,g})
        if any(len(d.faces[q])>4 for q in affected):
            continue
        result.append(dict(kind='diagonal',faces=affected,vertices=sorted({u for r in affected for u in d.faces[r]}),
                           triangles=[i,j],replace=triangles))
        occupied.update(affected)
    return result


def proposals(obj,d,report):
    need(report['token']==d.token, '过期诊断')
    constraints=limits(obj,True)
    actions=[]
    found=report['issues']
    if not constraints:
        actions.extend(rotations(d))
        used={f for action in actions for f in action['faces']}
        wrong={t['indices'][0] for t in found['winding']}
        repeated=set()
        for item in found['duplicate']:
            keep=item['indices'][0]
            a=d.faces[keep]
            repeated.update(item['indices'])
            for f in item['indices'][1:]:
                b=d.faces[f]
                if d.slots[f]==d.slots[keep] and d.smooth[f]==d.smooth[keep] and any(
                        a==b[k:]+b[:k] for k in range(len(b))):
                    actions.append(dict(kind='drop_duplicate',faces=[f],keep=keep,vertices=list(a)))
        for f in sorted({f for x in found['winding'] for f in x['faces']}):
            links=d.face_edges[f]
            if f in repeated or f in used or any(d.degree[e]>2 or d.sharp[e] or d.seams[e] for e in links):
                continue
            shared=[e for e in links if d.degree[e]==2]
            if len(shared)<2 or not all(e in wrong for e in shared):
                continue
            adjacent={t[0] for e in shared for t in d.links[e]}-{f}
            if adjacent & (used|repeated) or len(adjacent)<2:
                continue
            if any(sum(e in wrong for e in d.face_edges[g])>1 for g in adjacent):
                continue
            if len(d.faces[f])!=3 and len(shared)!=len(links):
                continue
            actions.append(dict(kind='flip',faces=[f],vertices=list(d.faces[f])))
            used.add(f)
        for item in found['fan']:
            v=item['indices'][0]
            if d.incident[v] & (used|repeated) or any(
                    d.degree[e]!=2 and d.degree[e]!=1 for f in d.incident[v] for e in d.face_edges[f]):
                continue
            parts=fan_parts(d,v)
            if len(parts)>1:
                actions.append(dict(kind='split_fan',faces=sorted(d.incident[v]),vertices=[v],parts=parts))
        for item in found['wire']:
            actions.append(dict(kind='drop_wire',edge=item['indices'][0],vertices=item['vertices']))
        for item in found['isolated']:
            actions.append(dict(kind='drop_point',vertices=item['vertices']))
    return dict(schema='daps.mesh.plan.1',object=d.name,token=d.token,
                blocked=constraints,locked_vertices=[],moves=[],max_distance=0.,
                actions=actions,options=report['options'])


def correction_mesh(obj,d,actions):
    need(not limits(obj,True),'禁止重建受保护的网格')
    points=d.xyz.tolist()
    original=list(range(len(points)))
    changed={}
    split=defaultdict(dict)
    remove_faces=set()
    remove_edges=set()
    remove_vertices=set()
    to_tri=set()
    reverse=set()
    for op in actions:
        k=op['kind']
        if k=='diagonal':
            to_tri.update(op['faces'])
            changed.update(zip(op['triangles'],op['replace']))
        elif k=='flip':
            reverse.update(op['faces'])
        elif k=='split_fan':
            v=op['vertices'][0]
            for piece in op['parts'][1:]:
                idx=len(points)
                points.append(points[v])
                original.append(v)
                for f in piece:
                    split[f][v]=idx
        elif k=='drop_duplicate':
            remove_faces.update(op['faces'])
        elif k=='drop_wire':
            remove_edges.add(op['edge'])
        elif k=='drop_point':
            remove_vertices.update(op['vertices'])
    remap={i:j for j,i in enumerate(i for i in range(len(points)) if i not in remove_vertices)}
    points=[points[i] for i in remap]
    original=[original[i] for i in remap]
    polygons=[]
    parent=[]
    triangles=defaultdict(list)
    for i,f in enumerate(d.pid):
        if f in to_tri:
            triangles[f].append(i)
    for i,face in enumerate(d.faces):
        if i in remove_faces:
            continue
        if i in to_tri:
            rows=[changed.get(j,d.tri[j]) for j in triangles[i]]
        elif i in reverse:
            rows=[face[:1]+face[1:][::-1]]
        else:
            rows=[face]
        for row in rows:
            polygons.append([remap[split[i].get(v,v)] for v in row])
            parent.append(i)
    wires=[tuple(remap[int(v)] for v in d.edges[i]) for i in np.flatnonzero(d.degree==0) if i not in remove_edges]
    need(len(points)>0 and polygons,'拒绝清空网格')
    m=bpy.data.meshes.new(obj.data.name+' · DAPS')
    m.from_pydata(points,wires,polygons)
    m.update()
    try:
        need(not m.validate(verbose=False,clean_customdata=False),'Blender 需要额外修网，已停止')
        for mat in obj.data.materials:
            m.materials.append(mat)
        m.polygons.foreach_set('material_index',d.slots[parent].copy())
        m.polygons.foreach_set('use_smooth',d.smooth[parent].copy())
        if d.seams.any() or d.sharp.any():
            for edge in m.edges:
                old=d.edge_lookup.get(tuple(sorted(original[i] for i in edge.vertices)))
                if old is not None:
                    edge.use_seam=bool(d.seams[old])
                    edge.use_edge_sharp=bool(d.sharp[old])
        m.update()
        need(len(m.polygons)==len(polygons) and all(tuple(p.vertices)==tuple(row) for p,row in zip(m.polygons,polygons)),
             '面序发生非预期变化')
        return m,dict(source_vertex=original,source_face=parent,dropped_faces=sorted(remove_faces),
                      dropped_vertices=sorted(remove_vertices),dropped_edges=sorted(remove_edges),
                      reversed_faces=sorted(reverse),split_faces=sorted(to_tri))
    except Exception:
        bpy.data.meshes.remove(m)
        raise


def moved_mesh(obj,d,moves,limit,locked):
    need(not limits(obj,False),'绑定、变形器、共享数据或自定义法线需要专项操作')
    need(type(limit) in (int,float) and math.isfinite(limit) and limit>0,'指定正的世界空间移动上限')
    coords=d.xyz.copy()
    seen=set()
    for move in moves:
        v=move['vertex']
        need(type(v) is int and 0<=v<len(coords) and v not in seen|locked,'点号无效、重复或已锁定')
        need(isinstance(move['offset'],list) and all(type(x) in (float,int) for x in move['offset']),'位移必须为数值')
        delta=np.asarray(move['offset'],dtype=float)
        need(delta.shape==(3,) and np.isfinite(delta).all(),'位移格式错误')
        coords[v]+=delta
        dist=np.linalg.norm(d.matrix[:3,:3].astype(float)@(coords[v].astype(float)-d.xyz[v]))
        need(0<dist<=limit,'位移无效或超过上限')
        seen.add(v)
    m=obj.data.copy()
    m.vertices.foreach_set('co',coords.ravel())
    m.update()
    return m,dict(moved_vertices=sorted(seen),max_distance=limit)


def make_copy(obj,plan,only=()):
    """Return an unlinked object. Never mutate the source. Validate before handing it back."""
    d=Data(obj)
    need(plan['schema']=='daps.mesh.plan.1' and plan['object']==d.name and plan['token']==d.token,
         '目标或版本已改变，请重新扫描')
    need(set(only)<=set(ACTIONS),'未知类别')
    locks=plan['locked_vertices']
    need(all(type(i) is int and 0<=i<len(d.xyz) for i in locks),'锁定点无效')
    locked=set(locks)
    before=scan(d,**plan['options'])
    actions=[op for op in plan['actions'] if not only or op['kind'] in only]
    moves=plan['moves']
    need(bool(actions)!=bool(moves),'保留一批修网操作或一组限幅位移，不可混用或为空')
    if actions:
        allowed={signature(op) for op in proposals(obj,d,before)['actions']}
        chosen={signature(op) for op in actions}
        need(chosen<=allowed and len(chosen)==len(actions),
             '修复项已改变或重复')
        affected={v for op in actions for v in op['vertices']}
        for op in actions:
            for f in op.get('faces',[]):
                affected.update(d.faces[f])
        need(not affected & locked, '操作影响锁定点或其所属面')
        m,change=correction_mesh(obj,d,actions)
    else:
        need(not only, '限幅位移与拓扑选项不能混用')
        m,change=moved_mesh(obj,d,moves,plan['max_distance'],locked)
    candidate=obj.copy()
    candidate.data=m
    candidate.name=obj.name+' · 精修候选'
    try:
        a=Data(candidate)
        if actions:
            need(np.array_equal(a.xyz,d.xyz[change['source_vertex']]), '拓扑操作改变了点位')
        else:
            need(np.array_equal(a.lv,d.lv) and np.array_equal(a.edges,d.edges) and
                 np.array_equal(a.tri,d.tri) and np.array_equal(a.slots,d.slots) and
                 np.array_equal(a.seams,d.seams) and set(a.uv)==set(d.uv) and
                 all(np.array_equal(a.uv[k],d.uv[k]) for k in d.uv),'移动改变了 UV、布线、三角化或材质')
            touched=np.isin(d.tri,change['moved_vertices']).any(axis=1)
            dot=(d.normals[touched]*a.normals[touched]).sum(1)
            need(len(dot)>0 and float(dot.min())>.5,'存在大幅法线翻折或未触及表面')
            change['min_normal_dot']=float(dot.min())
        after=scan(a,**plan['options'])
        for k,type_info in TYPES.items():
            if type_info[2]=='error':
                need(after['counts'][k]<=before['counts'][k],'新增拓扑冲突 '+k)
            if moves and (type_info[2]=='error' or k in ('sliver','crossing','near')):
                existing={tuple(t['indices']) for t in before['issues'][k]}
                need(all(tuple(t['indices']) in existing for t in after['issues'][k]),'移动产生新的问题 '+k)
        need(Data(obj).token==d.token,'原件已改变')
        change.update(actions=actions,moves=moves,before=before['counts'],after=after['counts'],
                      requires_uv_recheck=True,status='needs_visual_review',signoff=None)
        return candidate,change,after
    except Exception:
        bpy.data.objects.remove(candidate,do_unlink=True)
        if not m.users:
            bpy.data.meshes.remove(m)
        raise
