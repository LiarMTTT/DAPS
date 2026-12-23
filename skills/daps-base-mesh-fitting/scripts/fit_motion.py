"""Pose existing channels in their original rotation modes. No constraints, weight or rest edits."""
from math import radians, degrees
from mathutils import Quaternion,Vector
from fit_math import need

def unit(q):
    return q.normalized()

def axis(pb,index):
    return pb.bone.matrix_local.to_3x3().col[index].normalized()

def world_turn(pb,vector,angle):
    return Quaternion((pb.bone.matrix_local.to_3x3().inverted()@Vector(vector)).normalized(),radians(angle))

def hinge(pb,rest_tip,toward):
    """Choose a signed native cross-axis. The longitudinal axis is never a flexion axis."""
    d=unit(Vector(rest_tip)-pb.bone.head_local)
    goal=unit(Vector(toward))
    need(d.dot(axis(pb,1))>.97,'check joint to child direction')
    k=max((0,2),key=lambda i:abs(axis(pb,i).cross(d).dot(goal)))
    dot=axis(pb,k).cross(d).dot(goal)
    need(abs(dot)>.92,'resolve hinge and pole on this rig')
    return k,1 if dot>0 else -1

def turn(index,amount):
    return Quaternion(Vector(((1,0,0),(0,1,0),(0,0,1))[index]),radians(amount))

def set_rotation(pb,q,frame=None):
    """Write an action key only. Preserve the author's channel mode and quaternion hemisphere."""
    q=q.normalized()
    mode=pb.rotation_mode
    if mode=='QUATERNION':
        if pb.rotation_quaternion.dot(q)<0:q.negate()
        pb.rotation_quaternion=q
        path='rotation_quaternion'
    else:
        need(mode in ('XYZ','XZY','YXZ','YZX','ZXY','ZYX'),'inspect axis-angle rig')
        pb.rotation_euler=q.to_euler(mode,pb.rotation_euler)
        path='rotation_euler'
    if frame is not None:
        need(pb.keyframe_insert(data_path=path,frame=frame,group=pb.name),'cannot insert pose key')

def chain(rig,mapping,side):
    def get(name):return rig.pose.bones[mapping[name+'.'+side]]
    row={k:get(k) for k in ('shoulder','elbow','wrist','hip','knee','ankle')}
    row['clavicle']=row['shoulder'].parent
    need(row['elbow'].parent==row['shoulder'] and row['wrist'].parent==row['elbow'] and
         row['knee'].parent==row['hip'] and row['ankle'].parent==row['knee'],'review additional intermediate bones')
    row['bend']=hinge(row['elbow'],row['wrist'].bone.head_local,(0,-1,0))
    row['fold']=hinge(row['knee'],row['ankle'].bone.head_local,(0,1,0))
    return row

def determine_axes(rig,mapping):
    return {s:chain(rig,mapping,s) for s in ['L','R']}

def transformed_axis(bone,index,sign=1):
    return (bone.matrix.to_3x3().col[index]*sign).normalized()

def arc_angle(p0,p1,q0,q1,n):
    """Signed swing angle in the proximal moving frame. A pure axial roll reads zero."""
    def flat(v):
        return (v-n*v.dot(n)).normalized()
    a,b=flat(p1-p0),flat(q1-q0)
    from math import atan2
    return degrees(atan2(a.cross(b).dot(n),a.dot(b)))
