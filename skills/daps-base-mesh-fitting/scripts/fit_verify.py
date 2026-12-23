"""Independently sample the saved rest mesh, key blocks, cage, bones and projected sections."""
import bpy
import numpy as np
from fit_math import need, digest, strain, check_curve, X_JOINTS, Z_JOINTS
from fit_source import Study, coords, faces, mesh_identity, sha_struct
from fit_sections import Sections
from fit_contact import examine
from fit_head_uv import measure_atlas
from fit_neck import neck_motion


def evaluated(obj, graph):
    return coords(obj.evaluated_get(graph).data.vertices).astype(np.float64)


def error(a,b):
    need(np.shape(a)==np.shape(b) and np.isfinite(a).all(), 'invalid evaluation')
    return float(1000*np.max(np.linalg.norm(a-b,axis=-1)))


def keys(obj, expected, values):
    data=obj.data.shape_keys
    if not expected:
        need(not data, 'unexpected shapes')
        return 0.
    need(list(data.key_blocks.keys())==list(expected) and not obj.show_only_shape_key, 'shape names or display mode')
    worst=0.
    for k in data.key_blocks:
        need(not k.mute and not k.vertex_group and k.relative_key==data.reference_key and
             abs(k.value-values.get(k.name,0.))<.000001, 'incorrect shape state: '+k.name)
        worst=max(worst,error(coords(k.data),expected[k.name]))
    return worst


def read_joints(src, rig, study):
    # Nonuniform study targets are measurement landmarks only. No rest bone is moved.
    centres={k:study.fit.map(np.array(rig.data.bones[name].head_local[:])) for k,name in src.plan['landmarks'].items()}
    vals={k+'_z':float(50*(centres[k+'.L'][2]+centres[k+'.R'][2])) for k in Z_JOINTS}
    vals.update({k+'_x':float(50*(centres[k+'.L'][0]-centres[k+'.R'][0])) for k in (*X_JOINTS,'hip')})
    return centres,vals


def verify(src, path, plan_hash):
    # Recompute the expected stages from the original source, prior to opening the candidate.
    studies=[Study(src,recipe) for recipe in src.plan['variants']]
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    need(sc.get('plan_sha256')==plan_hash and sc.unit_settings.scale_length==1., 'plan or units changed')
    from fit_appearance import verify_assets, fingerprint
    from fit_scene import measurement_probes
    need(not bpy.data.libraries and not bpy.data.texts, 'unexpected external dependencies')
    need(sc.get('head_scope')=='body only' and
         {o.name for o in sc.objects if o.type=='MESH'}=={s.name+'.Body' for s in studies},'unexpected mesh or missing body')
    verify_assets(src.info['textures'],src.input_folder)
    for obj in bpy.data.collections:
        obj.hide_viewport=False
    measurement_probes(src,studies)
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    lines, summary, checks={},{},{}
    head_topology=None
    for s in studies:
        label=s.name
        body,head,cage,rig=[bpy.data.objects[label+'.'+t] for t in ('Body','Head','Cage','Rig')]
        for obj in (body,head):
            matrix=np.array(obj.matrix_world)
            matrix[0,3]-=body['offset_m']
            need(np.allclose(matrix,np.eye(4),atol=.00001), 'unexpected world coordinates')
        placement=np.eye(4)
        placement[:3,:3]*=s.fit.scale
        placement[:3,3]=[body['offset_m'],0,-s.fit.floor*s.fit.scale]
        need(np.allclose(np.array(rig.matrix_world),placement,atol=1e-6),'armature placement')
        mods=list(body.modifiers)
        need(len(mods)==2+src.info['empty_armature_slots'] and mods[0].object==cage
             and mods[0].vertex_group=='FIT.envelope' and head.modifiers[0].object==rig,'wrong modifier stack')
        from fit_binding import check_native
        check_native(body,rig,src.info)
        bones={b.name:np.array([b.head_local[:],b.tail_local[:]]) for b in rig.data.bones}
        bone_mm=max(error(x,src.bones[k]) for k,x in bones.items())
        landmarks,vals=read_joints(src,rig,s)
        target_mm=max(abs(x-vals[k])*10 for k,x in s.fit.values().items())
        key_mm=keys(body,s.keys,s.recipe['keys'])
        head_key_mm=keys(head,s.head_keys,{})
        coords_m=evaluated(body,graph)
        head_m=evaluated(head,graph)
        neck=src.neck
        mask=s.mask
        need(np.all(mask[neck]==0.) and len(cage.data.points)==63, 'missing cage protection')
        need([cage.data.points_u,cage.data.points_v,cage.data.points_w]==[3,3,7],'unexpected cage resolution')
        need(faces(head.data)==s.head_faces and np.array_equal(coords(head.data.polygons,'material_index',1,np.int32).ravel(),s.slots),
             'head topology or material assignment changed')
        head_id=sha_struct(s.head_faces)
        uv=coords(head.data.uv_layers['FIT.atlas'].uv,'vector',2)
        need(head.get('head_profile')==s.profile and np.array_equal(uv,s.head_uv),'head atlas or profile changed')
        head_uv=digest(uv)
        atlas=measure_atlas(uv,s.head_faces)
        if head_topology is None:
            head_topology=head_id
            for k,line in s.marks.items():
                check_curve(line['ids'],s.head_faces,k=='neck')
        need(head_id==head_topology,'zipper faces changed')
        need(error(head_m,s.head)<.05 and abs(head_m[:,2].max()-head_m[s.crown,2])<1e-7, 'head or crown drift')
        need(error(coords(body.data.vertices),s.basis)<.05,'basis drift')
        ident=mesh_identity(body,src.original_groups)
        ident['appearance']=fingerprint(body)
        need([x.name for x in body.material_slots]==src.info['material_slots'],'material slots differ')
        need(ident['appearance']==src.info['appearance'],'source material, face assignment or vertex colour changed')
        need(all(src.info[k]==v for k,v in ident.items()), 'topology, UV or weight error')
        bsha,hsha=digest(coords_m.astype('<f4')),digest(head_m.astype('<f4'))
        height_cm=100*float(head_m[s.crown,2]-coords_m[:,2].min())
        limits=strain(s.rest*s.fit.scale,coords_m,src.tri)
        section=Sections(coords_m,src.faces).measure(landmarks)
        traces={n:value.pop('samples') for n,value in section.items()}
        for k,trace in traces.items():
            section[k]['count']=len(trace)
        delta=np.linalg.norm(coords_m-s.staged,axis=-1)
        marks={k:v.tolist() for k,v in landmarks.items()}
        lines[label]=dict(joints_m=marks,neck=neck,neck_direction='front toward +X, closed',face=s.marks,
                          crown=s.crown,sections=traces)
        summary[label]=dict(id=label,recipe=s.recipe,**ident,body_sha256=bsha,head_sha256=hsha,
                            head_profile=s.profile,head_uv=head_uv,atlas=atlas,
                            head_topology=head_id,face_free_sha256=s.face_free,raw_body_cm=100*s.raw_height,
                            raw_to_neck_mean_cm=float(100*(s.rest[neck,2].mean()-s.fit.floor)),
                            floor_to_neck_mean_cm=float(100*(coords_m[neck,2].mean()-coords_m[:,2].min())),
                            scale=s.fit.scale,height_cm=height_cm,joints_cm=vals,sections=section,
                            cage_levels_m=np.linspace(s.center[2]-s.dims[2]/2,s.center[2]+s.dims[2]/2,7).tolist(),
                            cage_points=len(cage.data.points),locked_count=int((mask==0).sum()),
                            cage_motion_mm=1000*float(delta.max()),strain=limits,
                            surfaces=examine(src,s,coords_m,head_m,head))
        motion=neck_motion(body,head,rig,src.plan['landmarks'],neck,s.head_neck,neck_share=src.plan.get('neck_share',{}))
        summary[label]['neck_motion']=motion
        for pose in motion:
            if pose['mixed'] or pose['nearby_new'] or pose['head_contacts'] or pose['neck_area']['normal_turns']:
                print('Review neck',label,pose['name'],pose['mixed'],pose['nearby_new'],pose['head_contacts'],
                      pose['neck_area']['normal_turns'])
        checks[label]=dict(**ident,body_sha256=bsha,head_sha256=hsha,pose=rig.data.pose_position,
                           native_rig=src.info['native_rig'],native_skin=src.info['native_skin'],joint_space=rig['joint_space'],
                           head_uv=head_uv,
                           height_cm=height_cm,floor_cm=float(coords_m[:,2].min()*100),
                           seam_mm=error(coords_m[neck],head_m[s.head_neck]),
                           locked_mm=float(1000*delta[mask==0].max()),target_mm=target_mm,
                           cage_mm=error(coords_m,s.body),bone_mm=bone_mm,key_mm=key_mm,
                           head_key_mm=head_key_mm,shape_count=len(s.keys),bones=len(bones))
    return lines,summary,checks
