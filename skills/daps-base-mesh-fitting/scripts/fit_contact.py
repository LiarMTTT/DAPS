"""Surface diagnostics. Preserve base polygon IDs and distinguish inherited from introduced contacts."""
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from fit_math import strain, need

from fit_contract import POSES


def collisions(points, faces):
    tree=BVHTree.FromPolygons(points.tolist(),faces)
    hits={(i,j) for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j])}
    return tree,hits


def classify_pair(vertices,faces,pair):
    """Re-test both directions in float64. Distinct coincident vertex IDs remain distinct."""
    a,b=(vertices[list(faces[i])].astype(float) for i in pair)
    separation=float(np.min(np.linalg.norm(a[:,None,:]-b[None,:,:],axis=-1)))
    if len(a)!=3 or len(b)!=3:
        return 'polygon_review'
    # A split corner touching a supporting plane cannot be an interior crossing.
    # Test both half-spaces before the line/triangle test. Use the same 10 nm tolerance as below.
    if separation<=1.e-8:
        for side,plane in ((a,b),(b,a)):
            normal=np.cross(plane[1]-plane[0],plane[2]-plane[0])
            size=np.linalg.norm(normal)
            if size<=1.e-16:return 'degenerate'
            signed=(side-plane[0])@(normal/size)
            if (signed.min()>=-1.e-8 or signed.max()<=1.e-8) and np.max(np.abs(signed))>1.e-8:
                return 'coincident_vertex'
    for edges,t in ((a,b),(b,a)):
        x,y=t[1]-t[0],t[2]-t[0]
        normal=np.cross(x,y)
        length=np.linalg.norm(normal)
        if length<=1e-16:
            return 'degenerate'
        d=(edges-t[0])@(normal/length)
        for j in range(3):
            if min(d[j],d[j-1])>=-1.e-8 or max(d[j],d[j-1])<=1.e-8:
                continue
            q=(edges[j]*d[j-1]-edges[j-1]*d[j])/(d[j-1]-d[j])-t[0]
            uv=np.linalg.lstsq(np.column_stack([x,y]),q,rcond=None)[0]
            if np.min(uv)>1.e-7 and uv.sum()<1-1.e-7:
                return 'interior_crossing'
    return 'coincident_vertex' if separation<=1e-8 else 'boundary_review'


def examine(src,s,body,head,head_object):
    _,previous=collisions(s.rest,src.faces)
    body_tree,now=collisions(body,src.faces)
    q=np.array([(f[0],f[j],f[j+1]) for f in s.head_faces for j in range(1,len(f)-1)])
    neck0=set(src.neck)
    checkpoint=[]
    keys=head_object.data.shape_keys.key_blocks
    try:
        for a,b,c,d in POSES:
            controls={'Blink':a,'MouthOpen':b,'Smile':c,'Look.L':max(d,0.),'Look.R':max(-d,0.)}
            for key,value in controls.items():
                keys[key].value=value
            bpy.context.view_layer.update()
            graph=bpy.context.evaluated_depsgraph_get()
            deps=head_object.evaluated_get(graph)
            pts=np.empty_like(head,dtype=np.float32)
            deps.data.vertices.foreach_get('co',pts.ravel())
            pts=pts.astype(float)
            need(np.isfinite(pts).all(),'invalid expression')
            pred=s.head+sum((s.head_keys[k]-s.head)*v for k,v in controls.items())
            err=float(np.linalg.norm(pts-pred,axis=1).max())
            need(err<5e-6 and np.max(np.abs(pts[s.head_neck]-head[s.head_neck]))<1e-6,'face anchor drift')
            tree,self_hits=collisions(pts,s.head_faces)
            abut=dict(zip(src.neck,s.head_neck))
            # Contact at an explicitly paired vertex is expected, proximity to the socket alone is insufficient.
            mixed=[(i,j) for i,j in body_tree.overlap(tree) if not any(
                abut[v] in s.head_faces[j] for v in neck0.intersection(src.faces[i]))]
            stat=strain(head,pts,q)
            if self_hits or mixed or stat['normal_turns'] or stat['collapsed']:
                print('Review expression',s.name,controls,sorted(self_hits)[:4],sorted(mixed)[:4],stat)
            checkpoint.append(dict(blink=a,mouth=b,smile=c,gaze=d,contacts=len(self_hits),cross=len(mixed),
                                   turns=stat['normal_turns'],collapsed=stat['collapsed'],
                                   max_delta_mm=float(1000*np.linalg.norm(pts-head,axis=1).max()),
                                   expected_mm=err*1000))
    finally:
        for key in keys[1:]:
            key.value=0.
        bpy.context.view_layer.update()
    new=sorted(now-previous)
    changes=[dict(faces=list(pair),original=classify_pair(s.rest,src.faces,pair),
                  current=classify_pair(body,src.faces,pair)) for pair in new]
    return dict(body_source=len(previous),body_study=len(now),body_new=new,new_tests=changes,
                body_resolved=len(previous-now),body_existing_examples=sorted(now&previous)[:10],expressions=checkpoint)
