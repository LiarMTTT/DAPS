"""Describe low-resolution, Z-up half torsos without exporting vertices, face tables or artwork.

The lower opening must lie entirely inside the distal window. If the mesh is closed,
branched or the window is inconclusive there is no inferred edge count to bridge.
"""
from collections import Counter, defaultdict
import hashlib
from math import isfinite
import json


def demand(ok, msg):
    if not ok:
        raise ValueError(msg)


def graph(faces, count):
    uses=defaultdict(list)
    links=defaultdict(set)
    fan=defaultdict(list)
    for i,vertices in enumerate(faces):
        demand(len(vertices)>=3 and len(vertices)==len(set(vertices)),'invalid face')
        for a,b in zip(vertices,(*vertices[1:],vertices[0])):
            demand(0<=a<count and 0<=b<count,'index out of range')
            key=tuple(sorted((a,b)))
            uses[key].append(i)
            demand(len(uses[key])<=2,'non-manifold edge')
            links[a].add(b)
            links[b].add(a)
            fan[a].append(i)
    demand(links,'no faces')
    edge=defaultdict(set)
    for (a,b),ids in uses.items():
        if len(ids)==1:
            edge[a].add(b)
            edge[b].add(a)
    demand(all(len(x)==2 for x in edge.values()),'branched boundary')
    return uses,links,fan,edge


def cycles(edge):
    remaining=set(edge)
    while remaining:
        start=min(remaining)
        path=[start]
        while True:
            here=path[-1]
            remaining.remove(here)
            nxt=min(edge[here]-set(path[-2:-1]))
            if nxt==start:
                break
            demand(nxt in remaining,'repeated boundary')
            path.append(nxt)
        yield path


def strip(ring,uses,faces):
    """Continue only a bijective complete quad row across all real edges."""
    prior=set()
    current=list(ring)
    n=0
    while n<len(faces):
        dest={}
        row=set()
        reason='end'
        for a,b in zip(current,current[1:]+current[:1]):
            available=set(uses[tuple(sorted((a,b)))])-prior
            if len(available)!=1:
                reason='boundary'
                break
            i=next(iter(available))
            face=faces[i]
            if len(face)!=4 or i in row:
                reason='transition'
                break
            row.add(i)
            j=face.index(a)
            step=1 if face[(j+1)%4]==b else -1
            for source,target in ((a,face[(j-step)%4]),(b,face[(j+2*step)%4])):
                if source in dest and dest[source]!=target:
                    return n,'branch'
                dest[source]=target
        if len(row)!=len(current):
            return n,reason
        if len(set(dest.values()))!=len(current) or set(dest.values()) & set(current):
            return n,'merge'
        current=[dest[k] for k in current]
        n+=1
        prior |= row
    raise ValueError('cyclic quad strip')


def signature(indices,links,fan,faces,edge):
    """Local connectivity descriptor, invariant to vertex IDs. Equality does not authorise transfer."""
    def token(x):
        return hashlib.sha256(json.dumps(x,separators=(',',':')).encode('ascii')).hexdigest()[:20]
    codes={i:token((i in edge,len(links[i]),sorted(len(faces[f]) for f in fan[i]))) for i in indices}
    for _ in range(3):
        codes={i:token((codes[i],sorted(codes.get(j,'outside') for j in links[i]))) for i in indices}
    return token(sorted(codes.values()))


def describe(points,faces,lower=.08):
    demand(0<lower<.3 and len(points)>0,'choose a distal window')
    demand(all(len(p)==3 and all(isfinite(x) for x in p) for p in points),'bad coordinates')
    uses,links,fan,edge=graph(faces,len(points))
    lo=min(points[i][2] for i in links)
    h=max(points[i][2] for i in links)-lo
    demand(h>1e-7,'zero height')
    z=[(p[2]-lo)/h for p in points]
    loops=list(cycles(edge))
    distal=[ring for ring in loops if max(z[i] for i in ring)<lower]
    zones={}
    for name,a,b in [('scapular_band',.77,.924),('thorax',.61,.77),
                     ('waist',.46,.61),('pelvis',.23,.46),('proximal_thigh',0,.23)]:
        ids=[i for i in links if a<=z[i]<b]
        if not ids:
            continue
        interior=[i for i in ids if i not in edge]
        poles=[i for i in interior if len(links[i])!=4]
        face_ids={j for i in ids for j in fan[i]}
        zones[name]=dict(vertices=len(ids),internal=len(interior),poles=len(poles),
                         triangles=sum(len(faces[j])==3 for j in face_ids),
                         positive_y_poles=sum(points[i][1]>0 for i in poles),
                         degree=dict(sorted(Counter(len(links[i]) for i in interior).items())),
                         signature=signature(ids,links,fan,faces,edge))
    out=dict(vertices=len(points),unused_vertices=len(points)-len(links),polygons=len(faces),boundaries=len(loops),distal_count=len(distal),
             perimeter=None,quad_rows=None,stop=None,zones=zones)
    if len(distal)!=1:
        out['stop']='ambiguous' if distal else 'no_complete_distal_loop'
        return out
    ring=distal[0]
    rows,reason=strip(ring,uses,faces)
    out.update(perimeter=len(ring),quad_rows=rows,stop=reason)
    return out


def choose_join(a,b,*,forward=None,anchor=None):
    """A proposed operation, never an automatic seam or a vertex-number correspondence."""
    if a.get('distal_count')!=1 or b.get('distal_count')!=1:
        return 'check_opening'
    if a['perimeter']!=b['perimeter']:
        return 'design_transition'
    if forward is None or anchor is None:
        return 'mark_origin_and_direction'
    demand(type(forward) is bool and type(anchor) is int and 0<=anchor<a['perimeter'],'invalid correspondence')
    return 'trial_then_bend'


def turn_quad_pair(faces, count, edge, step=1):
    """Propose a new divider within two quads. Check geometry and deformation separately."""
    demand(step in (1,-1) and type(step) is int,'turn direction')
    uses,links,_,border=graph(faces,count)
    a,b=edge
    ids=uses.get(tuple(sorted(edge)),[])
    demand(len(ids)==2 and all(len(faces[i])==4 for i in ids),'choose two adjacent quads')
    def around(idx,start):
        poly=list(faces[idx])
        k=poly.index(start)
        return poly[k:]+poly[:k]
    first,second=ids
    if around(first,a)[1]!=b:
        first,second=second,first
    f,g=around(first,a),around(second,b)
    demand(f[1]==b and g[1]==a,'inconsistent face winding')
    ring=[a,g[2],g[3],b,f[2],f[3]]
    demand(len(set(ring))==6 and all(i not in border and len(links[i])==4 for i in ring),
           'need six distinct interior regular points')
    ring=ring[step:]+ring[:step]
    demand(ring[3] not in links[ring[0]],'divider already exists')
    result=list(faces)
    result[first]=tuple(ring[:4])
    result[second]=tuple(ring[3:]+ring[:1])
    _,after,_,bound=graph(result,count)
    demand(border==bound and sorted(len(after[i]) for i in ring)==[3,3,4,4,5,5],
           'boundary or pole count changed unexpectedly')
    return result
