"""Create editable studies in an empty background session. No operator operates on the user's open scene."""
import json
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from fit_contract import need
from fit_source import Study, coords, sha_struct
from fit_math import strain
from fit_head import MATERIALS


def material(name, rgb):
    m=bpy.data.materials.new('FIT.'+name)
    m.diffuse_color=(*rgb,1.)
    m.roughness=.73
    return m


def palette():
    colors=[(.74,.68,.58),(.046,.11,.15),(.046,.09,.12),(.89,.93,.89),
            (.018,.34,.36),(.007,.016,.024),(.99,1.,.97),(.38,.18,.15),(.09,.036,.04),
            (.53,.39,.31),(.03,.043,.048),(.069,.116,.15)]
    mats={k:material(k,v) for k,v in zip(MATERIALS,colors)}
    return mats


def put_object(obj, group, prefix, label):
    obj.name=prefix+'.'+label
    obj.data.name=obj.name
    need(obj.name==prefix+'.'+label, 'reserved object name exists')
    obj.parent=None
    obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.matrix_world=Matrix.Identity(4)
    obj.hide_viewport=False
    obj.hide_render=False
    obj.animation_data_clear()
    obj.data.animation_data_clear()
    obj.hide_select=False
    group.objects.link(obj)
    obj.hide_set(False)
    return obj


def make_rig(group,source,s):
    r=source.rig.copy()
    r.data=source.rig.data.copy()
    put_object(r,group,s.name,'Rig')
    r.data.pose_position='REST'
    # Never enter edit mode. Calibrate units and floor on the armature object only.
    for bone in r.pose.bones:
        for c in bone.constraints:
            if hasattr(c,'target') and c.target==source.rig:c.target=r
    r.scale=(s.fit.scale,)*3
    r.location.z=-s.fit.floor*s.fit.scale
    r['joint_space']='projected_static' if s.recipe.get('targets_cm') else 'object_uniform'
    from fit_binding import native_rig
    need(native_rig(r)==source.info['native_rig'],'rest binding changed during copy')
    return r


def make_lattice(group, s):
    data=bpy.data.lattices.new(s.name+'.Cage')
    data.points_u=3
    data.points_v=3
    data.points_w=7
    data.interpolation_type_u='KEY_LINEAR'
    data.interpolation_type_v='KEY_LINEAR'
    data.interpolation_type_w='KEY_LINEAR'
    cage=put_object(bpy.data.objects.new(s.name+'.Cage',data),group,s.name,'Cage')
    pts=coords(data.points).astype(float)
    size=np.ptp(pts,axis=0)
    need(np.min(size)>0 and np.allclose(pts.mean(0),0.),'lattice basis')
    cage.location=s.center
    cage.scale=s.dims/size
    cage.display_type='WIRE'
    cage.show_in_front=True
    cage.hide_render=True
    for i,pt in enumerate(data.points):
        x,y,z=pts[i]
        a,b=s.factors[i//9]
        pt.co_deform=(x*a,y*b,z)
    return cage


def technical_colors(mesh,rgba):
    name='FIT.study'
    need(name not in mesh.attributes,'reserved inspection colour exists')
    color=mesh.color_attributes.new(name,'FLOAT_COLOR','CORNER')
    color.data.foreach_set('color',np.asarray(rgba,'f').ravel())
    mesh.color_attributes.active_color=color


def make_body(group,source,s,rig,cage):
    obj=source.obj.copy()
    obj.data=source.obj.data.copy()
    put_object(obj,group,s.name,'Body')
    obj.show_only_shape_key=False
    m=obj.data
    if m.shape_keys:
        m.shape_keys.animation_data_clear()
        for k in m.shape_keys.key_blocks:
            k.data.foreach_set('co',s.keys[k.name].astype('f').ravel())
            k.value=s.recipe['keys'].get(k.name,0.)
        active=next(iter(s.recipe['keys']),'Basis')
        obj.active_shape_key_index=m.shape_keys.key_blocks.find(active)
    m.vertices.foreach_set('co',s.basis.astype('f').ravel())
    for mod in obj.modifiers:
        if mod.object==source.rig:mod.object=rig
    from fit_binding import native_skin
    need(native_skin(obj,rig)==source.info['native_skin'],'armature modifier changed')
    vg=obj.vertex_groups.new(name='FIT.envelope')
    for i in np.flatnonzero(s.mask>0):
        vg.add([int(i)],float(s.mask[i]),'REPLACE')
    mod=obj.modifiers.new('FIT · volume','LATTICE')
    mod.object=cage
    mod.vertex_group=vg.name
    obj.modifiers.move(len(obj.modifiers)-1,0)
    mark=obj.vertex_groups.new(name='FIT.neck')
    mark.add(source.neck,1.,'REPLACE')
    # Keep the original material slots, corner colours, smooth flags and UV selection.
    obj['source_object']=source.obj.name
    obj['source_sha256']=source.info['input_sha256']
    obj['fit_recipe']=json.dumps(s.recipe,ensure_ascii=False,sort_keys=True)
    obj['height_cm']=s.fit.height*100
    return obj


def make_face(group,source,s,rig,mats,body):
    mesh=bpy.data.meshes.new(s.name+'.Head')
    mesh.from_pydata(s.head.tolist(),[],s.head_faces)
    mesh.update()
    uv=mesh.uv_layers.new(name='FIT.atlas')
    uv.uv.foreach_set('vector',s.head_uv.ravel())
    obj=put_object(bpy.data.objects.new(s.name+'.Head',mesh),group,s.name,'Head')
    obj['head_profile']=s.profile
    for label in MATERIALS:
        mesh.materials.append(mats[label])
    mesh.polygons.foreach_set('material_index',np.asarray(s.slots,np.int32))
    swatch=np.array([mats[label].diffuse_color[:] for label in MATERIALS])
    technical_colors(mesh,np.repeat(swatch[s.slots],np.array([len(face) for face in s.head_faces]),axis=0))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(s.slots),bool))
    for name,p in s.head_keys.items():
        kb=obj.shape_key_add(name=name,from_mix=False)
        kb.data.foreach_set('co',p.astype('f').ravel())
        kb.value=0.
    for label,row in s.marks.items():
        vg=obj.vertex_groups.new(name='FIT.'+label)
        vg.add(row['ids'],1.,'REPLACE')
    head=obj.vertex_groups.new(name=source.plan['landmarks']['head'])
    head.add(list(range(len(s.head))),1.,'REPLACE')
    # Preserve the source ring's binding weights in the same order, not the closest face.
    src=body
    for old,new in zip(source.neck,s.head_neck):
        head.remove([new])
        for it in src.data.vertices[old].groups:
            bone=src.vertex_groups[it.group].name
            if bone in rig.data.bones:
                vg=obj.vertex_groups.get(bone) or obj.vertex_groups.new(name=bone)
                vg.add([new],it.weight,'REPLACE')
    bind=obj.modifiers.new('FIT · head','ARMATURE')
    bind.object=rig
    body_mod=next(m for m in src.modifiers if m.object==rig)
    bind.use_deform_preserve_volume=body_mod.use_deform_preserve_volume
    obj.active_shape_key_index=1
    obj['landmarks']=json.dumps(s.marks)
    mesh.update()
    return obj


def measurement_probes(source,studies):
    """Create disposable geometry only after opening the body-only study. Do not save this session."""
    mats=palette()
    for s in studies:
        body,rig=(bpy.data.objects[s.name+'.'+tag] for tag in ('Body','Rig'))
        head=make_face(body.users_collection[0],source,s,rig,mats,body)
        head.location.x=body['offset_m']
        head['measurement_only']=True
    bpy.context.view_layer.update()


def cameras(sc, dims):
    from mathutils import Euler
    target=Vector((0.,0.,.84))
    sc.render.resolution_x=2400
    sc.render.resolution_y=900
    sc.render.resolution_percentage=100
    for name,xyz in [('Front',(0,-9,0)),('Profile',(9,0,0)),('Back',(0,9,0)),('Quarter',(5,-8,0))]:
        c=bpy.data.cameras.new('FIT.'+name)
        c.type='ORTHO'
        c.ortho_scale=max(dims,5.4)
        obj=bpy.data.objects.new(c.name,c)
        obj.location=target+Vector(xyz)
        obj.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        sc.collection.objects.link(obj)
        obj.hide_set(True)
        if name=='Front':
            sc.camera=obj
    sc.render.engine='CYCLES'
    sc.display.shading.light='STUDIO'
    sc.display.shading.color_type='MATERIAL'
    sc.display.shading.show_cavity=True
    sc.display.shading.show_object_outline=False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.shading.type='MATERIAL'
                space.shading.show_cavity=True
                space.shading.show_object_outline=False
                space.region_3d.view_rotation=Euler((math.pi/2,0,0)).to_quaternion()
                space.region_3d.view_perspective='ORTHO'
                space.region_3d.view_location=target
                space.region_3d.view_distance=dims*.68


def build(source, output, plan_hash):
    sc=bpy.context.scene
    sc.name='DAPS · Fit'
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    sc['plan_sha256']=plan_hash
    sc['mode']='independent rest studies'
    from fit_appearance import relink_local, fingerprint
    relink_local(source.obj,source.input_folder,output,source.info['textures'])
    sc['head_scope']='body only'
    variants=source.plan['variants']
    trio=min(3,len(variants))
    studies=[]
    head_topology=None
    for i,row in enumerate(variants):
        s=Study(source,row)
        sanity=strain(s.rest*s.fit.scale,s.body,source.tri)
        need(not sanity['collapsed'] and not sanity['normal_turns'],'adjustment caused collapse or fold')
        if head_topology is None:
            head_topology=sha_struct(s.head_faces)
        need(head_topology==sha_struct(s.head_faces),'head topology changed')
        group=bpy.data.collections.new('FIT '+s.name)
        sc.collection.children.link(group)
        rig=make_rig(group,source,s)
        lattice=make_lattice(group,s)
        body=make_body(group,source,s,rig,lattice)
        need(fingerprint(body)==source.info['appearance'],'author appearance changed')
        need(len(body.data.vertices)==len(s.body),'vertex count changed')
        studies.append((group,body,lattice,rig,s))
    width=max(float(np.ptp(s.body[:,0])) for *_,s in studies)+.12
    for i,(group,body,lattice,rig,s) in enumerate(studies):
        offset=(i-(trio-1)*.5)*width if i<trio else 0.
        for o in (body,lattice,rig):
            o.location.x+=offset
            o['offset_m']=offset
        lattice.hide_set(True)
        rig.hide_set(True)
        if i>=trio:
            group.hide_viewport=True
            group.hide_render=True
    focus=studies[min(1,len(studies)-1)][1]
    bpy.context.view_layer.objects.active=focus
    focus.select_set(True)
    cameras(sc,max(5.36,width*trio+.10))
    bpy.context.view_layer.update()
    # Template objects and all unused author materials remain outside the saved scene.
    for item in (source.obj,source.rig):
        bpy.data.objects.remove(item,do_unlink=True)
    for blocks in (bpy.data.images,bpy.data.materials,bpy.data.node_groups,bpy.data.actions,
                   bpy.data.meshes,bpy.data.armatures,bpy.data.worlds):
        for item in blocks:
            if item.use_fake_user:
                item.use_fake_user=False
    bpy.data.orphans_purge(do_recursive=True)
    need(not any(o.name.endswith('.Head') for o in sc.objects),'measurement geometry is not deliverable')
    need(not output.exists(),'reserved candidate exists')
    result=bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,check_existing=True,relative_remap=False)
    need('FINISHED' in result and output.is_file(),'save failed')
