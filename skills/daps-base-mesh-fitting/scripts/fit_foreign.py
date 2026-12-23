"""Attach an already inspected FBX head without editing its mesh, keys or armature."""
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from fit_contract import file_hash
from fit_math import need, digest
from fit_source import coords, faces, mesh_identity, sha_struct
from fit_socket import align_head, boundary_from_seed, ring_samples, shell_band


def world_points(obj, graph=None):
    o=obj.evaluated_get(graph) if graph is not None else obj
    m=np.asarray(o.matrix_world,dtype=float)
    return coords(o.data.vertices).astype(float)@m[:3,:3].T+m[:3,3]


def fingerprint(o):
    mesh=o.data
    need(mesh.shape_keys and mesh.shape_keys.use_relative,'inspect key mode')
    keys=mesh.shape_keys.key_blocks
    return dict(mesh_identity(o),vertices=len(mesh.vertices),faces=len(mesh.polygons),
                basis=digest(coords(mesh.vertices)),keys=len(keys),
                channels=sha_struct([(x.name,x.relative_key.name,x.slider_min,x.slider_max,digest(coords(x.data))) for x in keys]),
                slots=digest(coords(mesh.polygons,'material_index',1,np.int32)))


def import_head(path, spec):
    need(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,'disable scripts in an empty background instance')
    need(not bpy.data.objects and path==path.resolve() and path.suffix.lower()=='.fbx'
         and file_hash(path)==spec['sha256'],'expect a pinned local FBX in a clean scene')
    need('FINISHED' in bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False,use_anim=False),
         'could not read FBX')
    mesh=bpy.data.objects[spec['object']]
    rig=bpy.data.objects[spec['armature']]
    need(len(bpy.data.objects)==2 and mesh.type=='MESH' and rig.type=='ARMATURE' and mesh.parent==rig and not rig.parent,
         'expected one mesh and one armature')
    need(len(mesh.modifiers)==1 and mesh.modifiers[0].type=='ARMATURE' and mesh.modifiers[0].object==rig,
         'check the head skinning modifier')
    ident=fingerprint(mesh)
    need(all(ident[k]==v for k,v in spec['expect'].items()),'unverified head revision')
    v=world_points(mesh)
    ids=boundary_from_seed(v,faces(mesh.data),**spec['rim'])
    keys=mesh.data.shape_keys.key_blocks
    need(not mesh.data.shape_keys.animation_data and all(k.relative_key==keys[0] and k.value==0 for k in list(keys)[1:]),
         'prepare a neutral relative Basis before attaching')
    matrix=np.asarray(mesh.matrix_world)[:3,:3]
    movement=[np.linalg.norm((coords(k.data)[ids]-coords(mesh.data.vertices)[ids])@matrix.T,axis=1).max() for k in keys]
    need(max(movement)<1.e-6,'opening moves under a facial key')
    return mesh,rig,dict(identity=ident,ring=ids,worst_key_mm=1000*float(max(movement)))


def attach(group, template, parent, body, head_bone, body_rim, head_rim, crown, heads, y, label, offset, *, pairing):
    """Fit the supplied head to its body pivot. Both surfaces and both bindings remain independent."""
    need(pairing=='confirmed','confirm compatible head and body before fitting')
    d=np.asarray(offset,float)
    need(d.shape==(3,) and np.isfinite(d).all() and abs(d[0])<1e-6 and abs(d[2])<=.10,'invalid head offset')
    head,face_rig=template
    sc=bpy.context.view_layer
    sc.update()
    need(parent.type=='ARMATURE' and parent.data.pose_position=='REST' and head_bone in parent.data.bones
         and np.allclose(np.array(body.matrix_world)[:3,:3],np.eye(3),atol=1e-6)
         and parent.get('joint_space','object_uniform')=='object_uniform','review parent space and rest state')
    before=mesh_identity(body)
    neutral=world_points(head)
    T=align_head(neutral,head_rim,crown,heads,y)
    T[:3,3]+=d
    face=face_rig.copy()
    face.data=face_rig.data.copy()
    face.name=label+'.Eyes'
    group.objects.link(face)
    face.parent=parent
    face.parent_type='BONE'
    face.parent_bone=head_bone
    sc.update()
    face.matrix_world=body.matrix_world@Matrix(T.tolist())@face_rig.matrix_world
    h=head.copy()
    h.parent=face
    h.modifiers[0].object=face
    h.name=label+'.Face'
    group.objects.link(h)
    sc.update()
    err=np.linalg.norm(world_points(h,bpy.context.evaluated_depsgraph_get())-np.array(body.location)-
                       (neutral@T[:3,:3].T+T[:3,3]),axis=1).max()
    need(err<3e-6,'head bind or scene transforms changed: '+str(err))
    h['body_id']=list(body_rim)
    h['head_id']=list(head_rim)
    h['head_matrix']=T.ravel().tolist()
    h['scale']=float(T[0,0])
    h['fit_mode']='independent_overlap'
    need(mesh_identity(body)==before and h.data==head.data,'changed source geometry')
    return h,face


def triangles(mesh):
    return coords(mesh.loop_triangles,'vertices',3,np.int32)


def overlap_check(bp,hp,bt,ht,rim,src):
    """Measure signed distance to the respective outer walls. A join is expected only under the skull."""
    def tree(p,t):
        return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
    def inside(bvh,loop):
        pts=ring_samples(loop)
        def depth(p):
            q=Vector(p)
            a,n,idx,s=bvh.find_nearest(q)
            return s*1000 if (a-q).dot(n)>0 else -s*1000
        return min(map(depth,pts))
    bm=shell_band(bt,rim,6)
    hm=shell_band(ht,src,8)
    hb=tree(hp,ht[hm])
    bb=tree(bp,bt[bm])
    neck=inside(hb,bp[rim])
    opening=inside(bb,hp[src])
    pairs=tree(bp,bt).overlap(tree(hp,ht))
    other=sum(not(bm[i] and hm[j]) for i,j in pairs)
    return dict(neck_inside_mm=float(neck),opening_inside_mm=float(opening),
                overlap_pairs=len(pairs)-other,other_contacts=int(other))


def socket_review(body,rig,face,bones,neck_share,capture=None,poses=None):
    from fit_neck import pose_reader,NECK_POSES
    bt,ht=triangles(body.data),triangles(face.data)
    rim,src=list(face['body_id']),list(face['head_id'])
    rows=[]
    with pose_reader(rig,bones,neck_share) as evaluate:
        for key,yaw,pitch,shrug in poses if poses is not None else NECK_POSES:
            result=evaluate(key,yaw,pitch,shrug)
            need(result is not None,'missing pose channels')
            _,share,shrug=result
            graph=bpy.context.evaluated_depsgraph_get()
            M=np.array(body.matrix_world)
            h=(world_points(face,graph)-M[:3,3])@np.linalg.inv(M[:3,:3]).T
            b=coords(body.evaluated_get(graph).data.vertices).astype(float)
            need(np.isfinite(h).all() and np.isfinite(b).all(),'invalid evaluated pose')
            stat=overlap_check(b,h,bt,ht,rim,src)
            stat.update(name=key,yaw=yaw,pitch=pitch,neck_share=share,shrug=shrug,
                        body_sha256=digest(b.astype('f')))
            rows.append(stat)
            if capture:capture(stat,b,h)
    return rows
