"""Cut a fitted surface on a reviewed loop. Correspondence is by source index, never distance."""
from dataclasses import dataclass
from collections import defaultdict
import numpy as np
from fit_math import need


def _cycle(rim):
    return zip(rim, rim[1:]+rim[:1])


def _indices(seq, count, name):
    ids=list(seq)
    need(all(not isinstance(i,(bool,np.bool_)) and isinstance(i,(int,np.integer)) and
             0<=i<count for i in ids),name+' indices')
    need(len(ids)==len(set(ids)),name+' duplicates')
    return [int(i) for i in ids]


@dataclass
class SurfacePart:
    # Source indices for each local element. Corners remain in original polygon order.
    points: np.ndarray
    faces: np.ndarray
    corners: np.ndarray
    polygons: list
    rim: list


def partition_surface(count, polygons, head_faces, rim):
    """A single, ordered, simple manifold neck ring with opposite open edges on the two outputs."""
    need(isinstance(count,int) and count>0,'vertex count')
    rim=_indices(rim,count,'rim')
    need(len(rim)>=3,'closed rim required')
    head=set(_indices(head_faces,len(polygons),'head face'))
    need(0<len(head)<len(polygons),'two nonempty parts required')
    ring=set(rim)
    offsets=[0]
    around=defaultdict(list)
    fans=defaultdict(list)
    parts=[[],[]]
    for i,poly in enumerate(polygons):
        p=_indices(poly,count,'face')
        need(len(p)>=3,'degenerate polygon')
        side=int(i in head)
        parts[side].append(i)
        offsets.append(offsets[-1]+len(p))
        if ring.isdisjoint(p):
            continue
        for j,v in enumerate(p):
            a,b=p[j-1],p[(j+1)%len(p)]
            if v in ring:
                fans[v].append((a,b))
            if v in ring or b in ring:
                around[min(v,b),max(v,b)].append((v,b,side))
    cross=set()
    for key,uses in around.items():
        need(len(uses)==2 and uses[0][:2]==uses[1][1::-1],'incomplete or flipped face fan at rim')
        if uses[0][2]!=uses[1][2]:
            cross.add(key)
    need(cross=={(min(a,b),max(a,b)) for a,b in _cycle(rim)},'cut does not follow the given rim')
    for v in ring:
        loop=dict(fans[v])
        need(len(loop)==len(fans[v])>=3 and set(loop)==set(loop.values()),'branched rim')
        current=seed=next(iter(loop))
        while current in loop:
            current=loop.pop(current)
        need(not loop and current==seed,'multiple fans at a rim point')
    def part(face_ids):
        original=sorted({int(v) for i in face_ids for v in polygons[i]})
        local={v:i for i,v in enumerate(original)}
        inds=[j for i in face_ids for j in range(offsets[i],offsets[i+1])]
        return SurfacePart(np.asarray(original),np.asarray(face_ids),np.asarray(inds),
                           [tuple(local[v] for v in polygons[i]) for i in face_ids],
                           [local[v] for v in rim])
    body,face=map(part,parts)
    need(set(body.points)&set(face.points)==ring,'unmapped second interface')
    need(len(body.points)+len(face.points)==count+len(rim),'loose vertices require explicit routing')
    return body,face


def paired_metrics(body, head, body_normals, head_normals):
    """Corresponding rim rows, same frame in metres. Check endpoints, tangents and smooth normals."""
    a,b,u,v=[np.asarray(x,dtype=float) for x in (body,head,body_normals,head_normals)]
    need(a.ndim==2 and a.shape[1]==3 and len(a)>=3 and a.shape==b.shape==u.shape==v.shape
         and all(np.isfinite(t).all() for t in (a,b,u,v)),'invalid rim inputs')
    def length(x):
        return np.linalg.norm(x,axis=-1)
    def angle(x,y):
        need(min(length(x).min(),length(y).min())>1.e-10,'zero vector or collapsed segment')
        return np.rad2deg(np.arctan2(length(np.cross(x,y)),np.sum(x*y,axis=1)))
    delta=length(a-b)*1000.
    turn=angle(np.roll(a,-1,axis=0)-a,np.roll(b,-1,axis=0)-b)
    normals=angle(u,v)
    return dict(pairs=len(a),gap_mm=float(delta.max()),tangent_deg=float(turn.max()),
                normal_deg=float(normals.max()),worst_gap=int(np.argmax(delta)),worst_normal=int(np.argmax(normals)))


def flexion_profile(points, front, up):
    """Ordered throat vertices in metres, from the lower support to the jaw.
    Report both local retreat and departure from the endpoint chord in the supplied view.
    The final rounding under the jaw can leave natural chord depth even without a reversal.
    """
    p=np.asarray(points,dtype=float)
    f,z=(np.asarray(axis,dtype=float) for axis in (front,up))
    need(p.ndim==2 and p.shape[1]==3 and len(p)>=3 and np.isfinite(p).all(),'invalid throat profile')
    for axis in (f,z):
        need(axis.shape==(3,) and np.isfinite(axis).all() and np.linalg.norm(axis)>1.e-9,'invalid profile axis')
    f=f/np.linalg.norm(f);z=z/np.linalg.norm(z)
    need(abs(f@z)<1.e-6,'non-orthogonal profile axes')
    mm=(p-p[0])*1000.
    forward,height=mm@f,mm@z
    need(np.all(np.diff(height)>1.e-6),'profile crosses itself or is out of order in this view')
    retreat=np.maximum.accumulate(forward)-forward
    chord=height*(forward[-1]/height[-1])-forward
    return dict(reversal_mm=float(retreat.max()),worst_row=int(np.argmax(retreat)),
                chord_mm=float(chord.max()),depth_change_mm=float(forward[-1]))
