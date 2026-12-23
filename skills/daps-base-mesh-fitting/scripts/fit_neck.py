"""Sample the fitted body and head in the same Blender dependency graph. Revert before returning."""
from math import radians
from contextlib import contextmanager
from mathutils import Quaternion, Vector
import bpy
import numpy as np
from fit_contact import collisions
from fit_math import need, strain
from fit_source import coords, faces

NECK_POSES=(('rest',0,0,0),('left',35,0,0),('right',-35,0,0),('up',0,-16,0),
            ('down',0,22,0),('shrug',0,0,10),('combined',26,16,8),('reset',0,0,0))


def local(bone,axis):
    return (bone.bone.matrix_local.to_3x3().inverted()@Vector(axis)).normalized()


@contextmanager
def pose_reader(rig,bones,neck_share):
    """Evaluate native pose channels for both a calibration probe and a separate supplied head."""
    view=bpy.context.view_layer
    before=rig.data.pose_position
    a,b=(rig.pose.bones[bones[k]] for k in ('neck','head'))
    shoulders=[]
    for side in ('L','R'):
        arm=rig.pose.bones[bones['shoulder.'+side]]
        clavicle=arm.parent
        if clavicle and clavicle.name not in bones.values() and (clavicle.bone.tail_local-arm.bone.head_local).length<.045:
            shoulders.append(clavicle)
    original=[(p,p.rotation_mode,p.matrix_basis.copy()) for p in [a,b]+shoulders]
    def evaluate(key,yaw,pitch,shrug):
        if shrug and len(shoulders)!=2:
            if not yaw:
                return None
            shrug=0
        share=neck_share.get(key,.32) if isinstance(neck_share,dict) else neck_share
        need(0<=share<=1, 'neck rotation fraction')
        for p,load in ((a,share),(b,1-share)):
            p.rotation_mode='QUATERNION'
            goal=Quaternion(local(p,(0,0,1)),radians(yaw)) @ Quaternion(local(p,(1,0,0)),radians(pitch))
            p.rotation_quaternion=Quaternion().slerp(goal,load)
        for sign,p in zip((-1,1),shoulders):
            p.rotation_mode='QUATERNION'
            p.rotation_quaternion=Quaternion(local(p,(0,1,0)),radians(sign*shrug))
        view.update()
        return b,share,shrug
    try:
        rig.data.pose_position='POSE'
        yield evaluate
    finally:
        for p,mode,matrix in original:
            p.rotation_mode=mode
            p.matrix_basis=matrix
        rig.data.pose_position=before
        view.update()


def neck_motion(body,head,rig,bones,ring,head_ring,capture=None,neck_share=.32,poses=NECK_POSES):
    view=bpy.context.view_layer
    bf,hf=faces(body.data),faces(head.data)
    zipper=[j for j,f in enumerate(hf) if set(f).intersection(head_ring)]
    need(zipper and len(ring)==len(head_ring), 'neck pair order')
    ids=dict(zip(ring,head_ring))
    neck=set(ring)
    tris=np.array([(hf[j][0],hf[j][i],hf[j][i+1]) for j in zipper for i in range(1,len(hf[j])-1)])
    rows=[]
    with pose_reader(rig,bones,neck_share) as evaluate:
        for key,yaw,pitch,shrug in poses:
            result=evaluate(key,yaw,pitch,shrug)
            if result is None:continue
            b,share,shrug=result
            graph=bpy.context.evaluated_depsgraph_get()
            bp,hp=[coords(o.evaluated_get(graph).data.vertices).astype(float) for o in (body,head)]
            need(np.isfinite(bp).all() and np.isfinite(hp).all(),'invalid evaluated pose')
            if key=='rest':
                b0,h0=bp,hp
            gap=float(np.linalg.norm(bp[ring]-hp[head_ring],axis=1).max()*1000)
            tb,body_hit=collisions(bp,bf)
            th,head_hit=collisions(hp,hf)
            mixed=[(i,j) for i,j in tb.overlap(th)
                   if not any(ids[v] in hf[j] for v in neck.intersection(bf[i]))]
            if key=='rest':
                before_hit=body_hit
            # A notch near the arm can be unrelated to the neck. Use rest locations to define the score window.
            if key=='rest':
                ref=b0[ring].mean(0)
                near={i for i,f in enumerate(bf) if np.linalg.norm(b0[list(f)].mean(0)-ref)<.195}
                region={i for i in near if np.linalg.norm(b0[list(bf[i])].mean(0)[:2]-ref[:2])<.105}
                band=np.array([(bf[i][0],bf[i][j],bf[i][j+1]) for i in sorted(region) for j in range(1,len(bf[i])-1)])
                rest_orientation=b.matrix.to_quaternion().copy()
            rot=b.matrix.to_quaternion() @ rest_orientation.inverted()
            expected=Quaternion((0,0,1),radians(yaw)) @ Quaternion((1,0,0),radians(pitch))
            orient=abs(float(expected.rotation_difference(rot).angle))
            st_body=strain(b0,bp,band)
            local_hits=[(i,j) for i,j in body_hit-before_hit if i in near or j in near]
            st=strain(h0,hp,tris)
            stats=dict(name=key,yaw=yaw,pitch=pitch,neck_share=share,shrug=shrug,seam_mm=gap,head_contacts=len(head_hit),
                       neck_area=st_body,orient_error_deg=float(np.degrees(min(orient,abs(2*np.pi-orient)))),
                       mixed=len(mixed),nearby_new=len(local_hits),collapsed=st['collapsed'],
                       peak=st['max_ratio'],minimum=st['min_ratio'],
                       head_travel_mm=float(np.linalg.norm(hp-h0,axis=1).max()*1000),
                       body_travel_mm=float(np.linalg.norm(bp-b0,axis=1).max()*1000))
            rows.append(stats)
            if capture:
                capture(stats,bp,hp)
    return rows
