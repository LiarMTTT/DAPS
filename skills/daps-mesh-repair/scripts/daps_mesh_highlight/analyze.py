"""Model-space snapshots, real topology and conservative proper intersections. No scene writes."""
from collections import defaultdict
from hashlib import sha256
from math import isfinite
import json

import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

# Chinese label, Blender domain, severity, viewport color in linear RGB
TYPES = {
    'degenerate': ('退化面', 'FACE', 'error', (1.0,.045,.018)),
    'zero_edge': ('零长度边', 'EDGE', 'error', (.96,.017,.033)),
    'duplicate': ('重面', 'FACE', 'error', (.88,.024,.18)),
    'multi': ('多面共边', 'EDGE', 'error', (1.,.03,.04)),
    'winding': ('绕向冲突', 'EDGE', 'error', (1.,.27,.012)),
    'fan': ('点上断开的面扇', 'VERT', 'error', (.86,.02,.28)),
    'isolated': ('孤立点', 'VERT', 'review', (1.,.54,.018)),
    'wire': ('无面边', 'EDGE', 'review', (1.,.49,.02)),
    'crossing': ('三角面交穿', 'FACE', 'review', (1.,.018,.5)),
    'sliver': ('针状三角面', 'FACE', 'review', (1.,.55,.01)),
    'near': ('同位或近邻点', 'VERT', 'review', (.53,.12,1.)),
    'branch': ('开边分叉', 'VERT', 'review', (.12,.75,.85)),
    'boundary': ('单侧开边', 'EDGE', 'info', (.005,.68,.89)),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def array(items, prop, width=1, dtype='<i4'):
    out = np.empty(len(items)*width,dtype=dtype)
    items.foreach_get(prop,out)
    return out.reshape(-1,width) if width>1 else out


def signature(*values):
    h=sha256()
    for value in values:
        if isinstance(value,np.ndarray):
            h.update(str((value.shape,value.dtype.str)).encode())
            h.update(value.tobytes())
        else:
            h.update(json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode())
        h.update(b'\0')
    return h.hexdigest()


class Data:
    def __init__(self,obj):
        need(obj and obj.type=='MESH' and obj.mode=='OBJECT' and not obj.data.is_editmode,
             '请先在对象模式同步目标网格')
        m=obj.data
        self.name=obj.name
        self.matrix=np.asarray(obj.matrix_world,dtype='<f4')
        self.xyz=array(m.vertices,'co',3,'<f4')
        self.world=(self.xyz.astype(float)@self.matrix[:3,:3].T)+self.matrix[:3,3]
        need(len(self.xyz) and np.isfinite(self.world).all(),'空网格或坐标非有限')
        self.scale=max(float(np.linalg.norm(np.ptp(self.world,axis=0))),1e-10)
        self.edges=array(m.edges,'vertices',2)
        self.lv=array(m.loops,'vertex_index')
        self.le=array(m.loops,'edge_index')
        self.starts=np.append(array(m.polygons,'loop_start'),np.int32(len(m.loops)))
        self.faces=[tuple(map(int,self.lv[a:b])) for a,b in zip(self.starts,self.starts[1:])]
        self.face_edges=[tuple(map(int,self.le[a:b])) for a,b in zip(self.starts,self.starts[1:])]
        self.slots=array(m.polygons,'material_index')
        self.smooth=array(m.polygons,'use_smooth',dtype='?')
        self.seams=array(m.edges,'use_seam',dtype='?')
        self.sharp=array(m.edges,'use_edge_sharp',dtype='?')
        self.uv={u.name:array(u.uv,'vector',2,'<f4') for u in m.uv_layers}
        self.tri=array(m.loop_triangles,'vertices',3)
        self.pid=array(m.loop_triangles,'polygon_index')
        self.keys=bool(m.shape_keys)
        self.mods=[mod.type for mod in obj.modifiers]
        self.token=signature('daps.mesh.diagnostic.1',self.name,m.name,self.matrix,self.xyz,self.edges,
                             self.lv,self.le,self.starts,self.tri,self.slots,self.smooth,self.seams,self.sharp,
                             [s.name for s in obj.material_slots],self.keys,self.mods,list(self.uv),*self.uv.values())
        self.links=[[] for e in self.edges]
        self.incident=[set() for p in self.xyz]
        for f,(verts,edges) in enumerate(zip(self.faces,self.face_edges)):
            for i,e in enumerate(edges):
                self.links[e].append((f,verts[i],verts[(i+1)%len(verts)]))
                self.incident[verts[i]].add(f)
        self.degree=np.array([len(x) for x in self.links],dtype='i')
        self.edge_lookup={tuple(sorted((int(a),int(b)))):e for e,(a,b) in enumerate(self.edges)}
        self.txyz=self.world[self.tri]
        cross=np.cross(self.txyz[:,1]-self.txyz[:,0],self.txyz[:,2]-self.txyz[:,0])
        self.area=np.linalg.norm(cross,axis=1)*.5
        self.normals=cross/np.maximum(2*self.area[:,None],1e-40)
        self.area_epsilon=max(1e-30,self.scale**2*1e-14)

    def coordinates(self,kind,indices):
        domain=TYPES[kind][1]
        if domain=='FACE':
            return sorted({v for f in indices for v in self.faces[f]})
        if domain=='EDGE':
            return sorted(set(map(int,self.edges[list(indices)].ravel())))
        return list(indices)

    def segments(self,kind,item):
        if kind=='crossing':
            return [item['segment']]
        if kind=='near':
            return [self.world[item['indices']].tolist()]
        domain=TYPES[kind][1]
        edges=set()
        if domain=='EDGE':
            edges.update(item['indices'])
        elif domain=='FACE':
            for i in item['indices']:
                edges.update(self.face_edges[i])
        return [self.world[self.edges[i]].tolist() for i in sorted(edges)]


def crossed_faces(d,cap=300000):
    """Strict two-sided tests. Ignore coplanar/touching pairs and shared vertices."""
    if not len(d.tri):
        return [],'complete'
    if len(d.tri)>300000:
        return [],'skipped_large_mesh'
    # Center and normalize before float32 BVH construction, keep final predicates in double.
    origin=d.world.mean(0)
    tree=BVHTree.FromPolygons(((d.world-origin)/d.scale).tolist(),d.tri.tolist(),all_triangles=True)
    candidates=tree.overlap(tree)
    if len(candidates)>2*cap+len(d.tri):
        return [],'skipped_dense_pairs'
    eps=max(d.scale*2e-8,1e-14)
    result={}
    for start in range(0,len(candidates),25000):
        a,b=np.asarray(candidates[start:start+25000],dtype='i').T
        valid=(a<b)&(d.pid[a]!=d.pid[b])&(d.area[a]>d.area_epsilon)&(d.area[b]>d.area_epsilon)
        valid&=~(d.tri[a,:,None]==d.tri[b,None,:]).any(axis=(1,2))
        a,b=a[valid],b[valid]
        p,q=d.txyz[a],d.txyz[b]
        na,nb=d.normals[a],d.normals[b]
        pa=np.sum((p-q[:,:1])*nb[:,None],axis=2)
        qb=np.sum((q-p[:,:1])*na[:,None],axis=2)
        tangent=np.cross(na,nb)
        norm=np.linalg.norm(tangent,axis=1)
        both=(pa.min(1)<-eps)&(pa.max(1)>eps)&(qb.min(1)<-eps)&(qb.max(1)>eps)&(norm>1e-8)
        if not both.any():
            continue
        tangent=tangent[both]/norm[both,None]
        a,b=a[both],b[both]
        def line(tri,sd):
            tri=tri[both]
            sd=sd[both]
            nxt=np.roll(sd,-1,axis=1)
            mask=(sd<0)!=(nxt<0)
            frac=sd/np.where(mask,sd-nxt,1.)
            delta=np.roll(tri,-1,axis=1)-tri
            endpoints=(tri+frac[:,:,None]*delta)[mask].reshape(-1,2,3)
            z=np.sum(endpoints*tangent[:,None],axis=2)
            return endpoints[:,0]-tangent*z[:,:1],z.min(1),z.max(1)
        anchor,l1,r1=line(p,pa)
        _,l2,r2=line(q,qb)
        lo,hi=np.maximum(l1,l2),np.minimum(r1,r2)
        for i in np.flatnonzero(hi-lo>eps):
            pair=tuple(sorted((int(d.pid[a[i]]),int(d.pid[b[i]]))))
            length=float(hi[i]-lo[i])
            if pair not in result or length>result[pair][0]:
                segment=anchor[i]+np.array([[lo[i]],[hi[i]]])*tangent[i]
                result[pair]=(length,segment.tolist())
    return [(p,*result[p]) for p in sorted(result)],'complete'


def crossing_groups(d, items):
    """Two contacts belong together only if both sides meet on neighboring faces."""
    if not items:
        return []
    adjacent=defaultdict(set)
    for rows in d.links:
        if len(rows)==2:
            a,b=rows[0][0],rows[1][0]
            if d.slots[a]==d.slots[b]:
                adjacent[a].add(b)
                adjacent[b].add(a)
    idx={tuple(row['indices']):i for i,row in enumerate(items)}
    unseen=set(range(len(items)))
    groups=[]
    while unseen:
        todo=[unseen.pop()]
        group=[]
        while todo:
            i=todo.pop()
            group.append(i)
            a,b=items[i]['indices']
            for u in adjacent[a]|{a}:
                for v in adjacent[b]|{b}:
                    j=idx.get((min(u,v),max(u,v)))
                    if j in unseen:
                        unseen.remove(j)
                        todo.append(j)
        anchor=max(group,key=lambda j:items[j]['length'])
        slots=sorted(map(int,d.slots[items[anchor]['indices']]))
        groups.append(dict(anchor=anchor,slots=slots,pairs=sorted(group),
                           span=sum(items[j]['length'] for j in group)))
    groups.sort(key=lambda g:(-g['span'],g['anchor']))
    for i,g in enumerate(groups):
        for j in g['pairs']:
            items[j]['group']=i
    return groups


def scan(d, *, intersections=True, near=1e-6, sliver=100.):
    need(type(intersections) is bool and type(near) in (int,float) and type(sliver) in (int,float),'无效检查选项')
    need(isfinite(near) and 0<=near<=.01 and isfinite(sliver) and sliver>=2,'距离或长细比阈值不合法')
    found={k:[] for k in TYPES}
    def mark(kind,indices,at=None,**extra):
        ids=list(map(int,indices))
        verts=d.coordinates(kind,ids)
        if at is None:
            at=d.world[verts].mean(0)
        found[kind].append(dict(indices=ids,vertices=verts,at=list(map(float,at)),**extra))

    n=len(d.xyz)
    degree=np.bincount(d.edges.ravel(),minlength=n)
    for v in np.flatnonzero(degree==0):
        mark('isolated',[v])
    border=np.bincount(d.edges[d.degree==1].ravel(),minlength=n)
    for v in np.flatnonzero(border>2):
        mark('branch',[v],count=int(border[v]))
    lengths=np.linalg.norm(d.world[d.edges[:,0]]-d.world[d.edges[:,1]],axis=1)
    for e in np.flatnonzero(lengths<=d.scale*1e-10):
        mark('zero_edge',[e])
    neighbors=[[] for _ in range(n)]
    multi=set()
    for e,rows in enumerate(d.links):
        count=len(rows)
        faces=[r[0] for r in rows]
        if count!=2:
            label='wire' if count==0 else 'boundary' if count==1 else 'multi'
            mark(label,[e],faces=faces)
            if count>2:
                multi.update(map(int,d.edges[e]))
        else:
            if rows[0][1]==rows[1][1]:
                mark('winding',[e],faces=faces)
            for v in d.edges[e]:
                neighbors[v].append(tuple(faces))
    for v,parts in enumerate(d.incident):
        if len(parts)<2 or v in multi:
            continue
        parent={f:f for f in parts}
        def find(f):
            while parent[f]!=f:
                parent[f]=parent[parent[f]]
                f=parent[f]
            return f
        for a,b in neighbors[v]:
            parent[find(a)]=find(b)
        groups=len({find(f) for f in parts})
        if groups>1:
            mark('fan',[v],groups=groups,faces=sorted(parts))
    matching=defaultdict(list)
    for i,verts in enumerate(d.faces):
        matching[tuple(sorted(verts))].append(i)
    for ids in matching.values():
        if len(ids)>1:
            mark('duplicate',ids)
    bad=set(map(int,d.pid[d.area<=d.area_epsilon]))
    bad.update(f for f,face in enumerate(d.faces) if len(set(face))!=len(face))
    for f in sorted(bad):
        mark('degenerate',[f])
    lengths2=np.sum((d.txyz-np.roll(d.txyz,-1,axis=1))**2,axis=2)
    ratio=lengths2.max(1)/np.maximum(2*d.area,1e-40)
    thin={}
    for i in np.flatnonzero(ratio>sliver):
        f=int(d.pid[i])
        if f not in bad:
            thin[f]=max(thin.get(f,0.),float(ratio[i]))
    for f,r in sorted(thin.items()):
        mark('sliver',[f],ratio=round(r,4))
    near_status='disabled'
    if near>0:
        near_status='complete'
        centered=(d.world-d.world.mean(0))/d.scale
        tree=KDTree(n)
        for i,co in enumerate(centered):
            tree.insert(co,i)
        tree.balance()
        for i,co in enumerate(centered):
            for loc,j,dist in tree.find_range(co,near+1e-7):
                if j<=i:
                    continue
                length=float(np.linalg.norm(d.world[i]-d.world[j]))
                if length<=d.scale*near:
                    mark('near',[i,j],distance=length)
            if len(found['near'])>=100000:
                near_status='partial_dense_pairs'
                break
    cross_status='disabled'
    if intersections:
        pairs,cross_status=crossed_faces(d)
        for ids,length,segment in pairs:
            mark('crossing',ids,at=np.mean(segment,0),segment=segment,length=length)
    return dict(schema='daps.mesh.scan.1',token=d.token,object=d.name,
        target='stored base mesh, world coordinates',matrix=d.matrix.tolist(),diagonal=d.scale,
        modifiers=d.mods,shape_keys=d.keys,uv_layers=list(d.uv),
        size=dict(vertices=n,edges=len(d.edges),faces=len(d.faces),triangles=len(d.tri)),
        options=dict(intersections=intersections,near=near,sliver=sliver),
        thresholds=dict(min_area=d.area_epsilon,near_distance=d.scale*near),
        coverage=dict(near=near_status,crossing=cross_status),
        counts={k:len(rows) for k,rows in found.items()},issues=found,
        crossing_groups=crossing_groups(d,found['crossing']),
        categories={k:dict(label=label,domain=domain,severity=severity) for k,(label,domain,severity,_) in TYPES.items()},
        status='needs_visual_review',signoff=None)
