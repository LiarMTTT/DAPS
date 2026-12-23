"""UV child: static handoff and matching native Workbench/Cycles proof views."""
from pathlib import Path
import math
import os
import shutil

import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

from uv_workflow import frozen, validate_plan
from uv_mesh import Mesh, require
from uv_console import read, sha, open_mesh, save_reopen
from uv_materials import model_facts, equal_sampling, bound_images, upstream
from uv_assemble import load_patch
from texture_job import signature


def file_hashes(out):
    return {p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()}


def aim(obj, center, direction, width):
    camera = obj.data
    obj.location = center+direction.normalized()*width*4
    obj.rotation_euler = (center-obj.location).to_track_quat('-Z','Y').to_euler()
    camera.type='ORTHO'
    camera.ortho_scale=width
    camera.clip_start=max(width*.0001,1e-6)
    camera.clip_end=width*30


def lighting(sc, obj, direction=(0,-1,0), frame=None):
    """Neutral check scene. Do not import lighting or camera defaults from a working scene."""
    corners=np.asarray([tuple(obj.matrix_world@Vector(p)) for p in obj.bound_box])
    center=Vector((corners.max(0)+corners.min(0))*.5)
    extent=float(max(np.ptp(corners,axis=0)))
    require(extent>1e-6 and np.isfinite(extent), 'check bounds')
    vec=Vector(direction)
    require(vec.length>1e-6 and np.isfinite(vec.length), 'invalid direction')
    q=(-vec).to_track_quat('-Z','Y')
    width=max(np.ptp(corners@np.array(q.to_matrix())[:,:2],axis=0))*1.09
    if frame:
        require(np.isfinite(frame).all() and frame[3]>0, 'invalid frame')
        center,width=Vector(frame[:3]),frame[3]
    cam=bpy.data.objects.new('DAPS Camera',bpy.data.cameras.new('DAPS Camera'))
    sc.collection.objects.link(cam)
    sc.camera=cam
    aim(cam,center,vec,float(width))
    cam.location=center+vec.normalized()*max(width,extent)*4
    cam.data.clip_end=max(width,extent)*10
    world=bpy.data.worlds.new('DAPS Light')
    sc.world=world
    if not world.node_tree:
        world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.95,.94,1.,1.)
    bg.inputs[1].default_value=.52
    lights=[cam]
    for label,delta,energy,color in [
            ('Key',(-1.3,1.5,2.1),39.,(1.,.92,.88)),('Fill',(1.5,.5,1.6),18.,(.84,.91,1.)),
            ('Rim',(.7,1.7,-1.4),42.,(.9,.87,1.))]:
        data=bpy.data.lights.new(label,'AREA')
        data.shape='DISK'
        data.size=extent*1.6
        data.energy=extent**2*energy
        data.color=color
        lamp=bpy.data.objects.new(label,data)
        sc.collection.objects.link(lamp)
        lamp.location=center+(q@Vector(delta))*extent
        lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
        lights.append(lamp)
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=24
    sc.cycles.max_bounces=3
    sc.cycles.use_denoising=True
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=sc.render.resolution_y=1024
    sc.render.resolution_percentage=100
    sc.render.film_transparent=True
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGBA'
    return center,float(width),lights


def proof(args, obj):
    require(64<=args.pixels<=4096 and 1<=args.samples<=256, 'check proof resolution and samples')
    sc=bpy.data.scenes.new('DAPS QA')
    bpy.context.window.scene=sc
    target=obj.copy()
    sc.collection.objects.link(target)
    target.hide_render=False
    target.hide_viewport=False
    target.hide_set(False)
    bpy.context.view_layer.update()
    center,width,_=lighting(sc,target,args.direction,args.frame)
    sc.render.resolution_x=sc.render.resolution_y=args.pixels
    sc.cycles.samples=args.samples
    sc.display.render_aa='16'
    shade=sc.display.shading
    shade.show_cavity=False
    shade.show_shadows=False
    shade.show_specular_highlight=False
    shade.show_object_outline=False
    def frame(label, light, color):
        sc.render.engine='CYCLES' if light=='CYCLES' else 'BLENDER_WORKBENCH'
        if light!='CYCLES':
            shade.light=light
            shade.color_type=color
        # Blender 5 treats braces and # in render.filepath as template tokens.
        # Use the literal file API for project and sandbox paths that contain them.
        require(bpy.ops.render.render(write_still=False,scene=sc.name)=={'FINISHED'}, 'render failed')
        bpy.data.images['Render Result'].save_render(filepath=str(args.out/(label+'.png')),scene=sc)
        require((args.out/(label+'.png')).is_file(),'no proof image')
    frame('01-material','STUDIO','MATERIAL')
    for slot in target.material_slots:
        if not slot.material or not slot.material.node_tree:
            continue
        nodes=slot.material.node_tree.nodes
        out=next((n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if out and out.inputs['Surface'].is_linked:
            shader=out.inputs['Surface'].links[0].from_node
            if shader.type=='BSDF_PRINCIPLED' and shader.inputs['Base Color'].is_linked:
                nodes.active=shader.inputs['Base Color'].links[0].from_node
    frame('02-texture','STUDIO','TEXTURE')
    frame('03-flat','FLAT','TEXTURE')
    frame('04-cycles','CYCLES',None)
    return dict(center=list(center), width=width, direction=args.direction, pixels=args.pixels,
                samples=args.samples, light='neutral isolated studio', active_texture='Base Color')


def verify(args):
    obj=open_mesh(args.source,args.object)
    facts=model_facts(obj)
    resources={}
    for item in facts['materials']:
        mat=obj.material_slots[item['index']].material
        nodes=mat.node_tree.nodes
        output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        shader=upstream(output,'Surface','BSDF_PRINCIPLED')
        paths=[(upstream(shader,'Base Color','TEX_IMAGE'),item['base'])]
        if item['orm']:
            sep=upstream(shader,'Metallic','SEPARATE_COLOR')
            paths.append((upstream(sep,'Color','TEX_IMAGE'),item['orm']))
        for node,row in paths:
            img=node.image
            if not img.packed_file:
                path=Path(bpy.path.abspath(img.filepath,library=img.library)).resolve()
                try:
                    key=os.path.relpath(path,args.source.parent)
                except ValueError:
                    key=str(path)
                resources[key]=row['sha256']
    result=dict(schema='daps.uv.verify.1',status='needs_visual_review', model=facts,
                external_images=resources,signoff=None)
    if args.compare:
        other=read(args.compare)
        require(other['schema'] in ('daps.uv.build.1','daps.uv.verify.1') and
                other['status']=='needs_visual_review', 'incomplete comparison baseline')
        result['compared']=equal_sampling(facts,other['model']) | dict(report_sha256=sha(args.compare))
    if args.proof:
        result['proof']=proof(args,obj)
    for name,digest in resources.items():
        require(sha(args.source.parent/name)==digest,'external image changed during verification')
    result['files']=file_hashes(args.out)
    return result


def material(label, layer, base, orm):
    mat=bpy.data.materials.new(label)
    if not mat.node_tree:
        mat.use_nodes=True
    tree=mat.node_tree
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    coord=tree.nodes.new('ShaderNodeUVMap')
    coord.location=(-1020,150)
    coord.uv_map=layer

    def node(image,y):
        texture=tree.nodes.new('ShaderNodeTexImage')
        texture.image=image
        texture.interpolation='Linear'
        texture.extension='EXTEND'
        texture.location=(-770,y)
        tree.links.new(coord.outputs['UV'],texture.inputs['Vector'])
        return texture

    tex=node(base,320)
    tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    if orm:
        rgb=tree.nodes.new('ShaderNodeSeparateColor')
        rgb.location=(-410,-90)
        rgb.mode='RGB'
        tree.links.new(node(orm,-50).outputs['Color'],rgb.inputs['Color'])
        tree.links.new(rgb.outputs['Green'],bs.inputs['Roughness'])
        tree.links.new(rgb.outputs['Blue'],bs.inputs['Metallic'])
        name='glTF Material Output'
        group=bpy.data.node_groups.get(name)
        if not group:
            group=bpy.data.node_groups.new(name,'ShaderNodeTree')
            group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
            group.nodes.new('NodeGroupInput')
        ao=tree.nodes.new('ShaderNodeGroup')
        ao.location=(-215,-460)
        ao.node_tree=group
        tree.links.new(rgb.outputs['Red'],ao.inputs['Occlusion'])
    for n in tree.nodes:
        n.select=n==tex
    tree.nodes.active=tex
    return mat


def relink(original, base, orm):
    """Retain the original shader and parameters on a same-UV repair."""
    # Already isolated by libraries.load, retaining the ID avoids renaming .001 on every revision.
    mat=original
    nodes=mat.node_tree.nodes
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    shader=upstream(out,'Surface','BSDF_PRINCIPLED','BSDF')
    tex=upstream(shader,'Base Color','TEX_IMAGE','Color')
    keep=[tex]
    if orm:
        data=upstream(upstream(shader,'Metallic','SEPARATE_COLOR','Blue'),'Color','TEX_IMAGE','Color')
        data.image=orm
        keep.append(data)
    require(not any(n.type=='TEX_IMAGE' and n not in keep for n in nodes),
            'extra textures need a shader-preserving repair in the source project')
    require(not any(n.type=='GROUP' and (not n.node_tree or n.node_tree.name!='glTF Material Output') for n in nodes),
            'custom groups need a separate shader review')
    tex.image=base
    nodes.active=tex
    return mat


def copy_image(args, receipt, suffix, slot):
    spec=receipt[slot]
    if not spec:
        return None
    path=(args.checked.parent/spec['file']).resolve(strict=True)
    require(path.suffix.lower()=='.png' and sha(path)==spec['sha256'], 'image changed after check')
    relative='Textures/'+receipt['id']+'_'+suffix+'.png'
    target=args.out/relative
    shutil.copyfile(path,target)
    require(sha(target)==spec['sha256'], 'texture copy mismatch')
    image=bpy.data.images.load(str(target),check_existing=False)
    image.colorspace_settings.name='sRGB' if slot=='base' else 'Non-Color'
    require(image.has_data or min(image.size)>0, 'unreadable texture')
    require(list(image.size)==[receipt['atlas_size']]*2,'image size mismatch')
    image.filepath_raw='//'+relative
    return image


def checked_parts(args, spec, layout, checked, source):
    """Reload the exact candidate meshes. Never trust face counts as a mapping."""
    obj=open_mesh(args.source,spec['object'])
    mesh=frozen(obj)
    selections=validate_plan(obj,mesh,spec,source)
    rows=layout['atlases']
    require(layout['token']==mesh.token and layout['faces']==len(mesh.normals) and
            len(rows)==len(selections)==len(checked['atlases']), 'scope mismatch')
    cache={}
    for i,(row,receipt) in enumerate(zip(rows,checked['atlases']),1):
        require(row['id']==receipt['id']==f'{i:02d}' and row['status']=='needs_visual_review'
                and row['part']==receipt['part']==selections[i-1]['part'], 'wrong atlas or order')
        if receipt['action'] in ('keep','repair'):
            require(spec['mode']=='reuse', 'protected pixels require unchanged UVs')
            info=bound_images(obj,mesh,selections[i-1]['faces'],spec['layer'],cache)
            require(info==row['original'] and info['base'] and info['base']==receipt['original_sha256']
                    and info['orm']==(receipt['orm'] or {}).get('sha256'), 'original images changed')
            if receipt['action']=='keep':
                require(receipt['base']['sha256']==info['base'], 'keep changed a texture')
            else:
                require(receipt['pixels']['protected_pixels']=='unchanged', 'repair has no pixel evidence')
        else:
            require(receipt['action']=='new', 'unknown painting mode')
        if receipt['action']!='keep':
            require(receipt['pixels']['image_sha256']==receipt['base']['sha256'], 'missing checked result')
    patches=[]
    for row,sel,receipt in zip(rows,selections,checked['atlases']):
        folder=args.layout/row['id']
        require(sha(folder/'surface.npz')==row['surface_sha256'], 'surface changed after painting')
        require(sha(folder/'template.json')==row['template']==receipt['template'], 'stale template')
        patch=load_patch(folder,mesh)
        require(not patch['painted'] and patch['faces']==sorted(sel['faces']) and
                patch['uv_sha256']==receipt['uv_sha256'] and patch['size']==receipt['atlas_size'],
                'patch identity or UV mismatch')
        if spec['mode']=='reuse':
            require(np.array_equal(mesh.uv[spec['layer']][patch['loops']],patch['uv']), 'reused UV differs')
        patches.append(patch)
    return mesh,patches


def isolate(source, base):
    """Append only this mesh datablock, never the source UI, scenes or other objects."""
    obj=open_mesh(source,base.name)
    require(Mesh(obj).token==base.token and all(slot.link=='DATA' for slot in obj.material_slots),
            'mesh changed or object-level materials need a separate working copy')
    data_name=obj.data.name
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source),link=False) as (available,selected):
        require(data_name in available.meshes, 'missing local mesh')
        selected.meshes=[data_name]
    mesh=selected.meshes[0]
    obj=bpy.data.objects.new(base.name,mesh)
    obj['source_sha256']=base.source
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world=Matrix(base.matrix)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.context.view_layer.update()
    recovered=Mesh(obj)
    require(recovered.geometry==base.geometry and np.array_equal(recovered.slots,base.slots),
            'mesh/transform drift on isolation')
    return obj


def assign(args, obj, base, spec, patches, checked):
    mesh=obj.data
    old=list(mesh.materials)
    retained={old[k] for part,receipt in zip(patches,checked['atlases']) if receipt['action']!='new'
              for k in np.unique(base.slots[part['faces']])}
    for mat in old:
        if mat and mat not in retained:
            mat.name='DAPS Previous'
    mats=[]
    slots=np.full(len(base.normals),-1,dtype='<i4')
    atlas=slots.copy()
    coords=np.zeros((len(base.verts),2),dtype='<f4')
    marks=np.zeros(len(base.edges),dtype=bool)
    if spec['mode']=='reuse':
        layer=spec['layer']
    else:
        require(args.layer.strip() and args.layer not in base.uv,
                'set --layer to a fresh name to retain any previous UVs')
        layer=mesh.uv_layers.new(name=args.layer,do_init=False).name
        require(layer==args.layer, 'check the requested layer name')
    (args.out/'Textures').mkdir()
    for idx,(patch,receipt) in enumerate(zip(patches,checked['atlases'])):
        rows=np.asarray(patch['faces'],dtype='i')
        require(np.all(atlas[rows]<0), 'duplicate face owner')
        atlas[rows]=idx
        coords[patch['loops']]=patch['uv']
        marks[patch['cuts']]=True
        color=copy_image(args,receipt,'BaseColor','base')
        orm=copy_image(args,receipt,'ORM','orm')
        if receipt['action']=='new':
            slots[rows]=len(mats)
            mats.append(material(receipt['part'],layer,color,orm))
        else:
            for original in np.unique(base.slots[rows]):
                slots[rows[base.slots[rows]==original]]=len(mats)
                mats.append(relink(old[original],color,orm))
    require((slots>=0).all() and (atlas>=0).all(), 'unassigned faces')
    for e,loops in enumerate(base.links):
        if len(loops)==1 or len({atlas[base.faces[l]] for l in loops})>1:
            marks[e]=True
    if spec['mode']=='reuse':
        require(np.array_equal(base.uv[layer],coords), 'reuse altered UVs')
        marks=base.seams
    mesh.materials.clear()
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',slots)
    mesh.edges.foreach_set('use_seam',marks)
    mesh.uv_layers[layer].uv.foreach_set('vector',coords.ravel())
    mesh.uv_layers.active=mesh.uv_layers[layer]
    mesh.uv_layers[layer].active_render=True
    mesh.update()
    return slots,layer,coords,atlas


def build(args):
    spec=read(args.layout/'plan.json')
    layout=read(args.layout/'layout.json')
    checked=read(args.checked)
    source=sha(args.source)
    receipt=checked.pop('proof_id')
    require(checked['schema']=='daps.uv.checked.1' and checked['status']=='needs_reprojection_and_review'
            and checked['signoff'] is None and receipt==signature(checked), 'invalid painting receipt')
    require(layout['schema']=='daps.uv.layout.1' and layout['status']=='needs_visual_review'
            and sha(args.layout/'layout.json')==checked['layout_sha256']
            and layout['plan_sha256']==sha(args.layout/'plan.json') and
            layout['source_sha256']==source==checked['source_sha256'], 'wrong source, plan or layout')
    base,patches=checked_parts(args,spec,layout,checked,source)
    obj=isolate(args.source,base)
    slots,layer,uv,atlas=assign(args,obj,base,spec,patches,checked)
    sc=bpy.context.scene
    center,width,lights=lighting(sc,obj)
    for ob in lights:
        ob.hide_set(True)
    sc.render.filepath='//Render/'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='TEXTURE'
                space.shading.show_specular_highlight=False
                space.overlay.show_overlays=False
                ref=space.region_3d
                ref.view_perspective='ORTHO'
                ref.view_location=center
                ref.view_rotation=Quaternion((math.sqrt(.5),math.sqrt(.5),0,0))
                ref.view_distance=width*1.45
    model=save_reopen(obj,args.out/'model.blend')
    post=Mesh(model)
    require(post.geometry==base.geometry and np.array_equal(post.uv[layer],uv) and
            np.array_equal(post.slots,slots) and not model.hide_render,'output changed on reopening')
    facts=model_facts(model)
    for item in facts['materials']:
        owner,=np.unique(atlas[slots==item['index']])
        expected=checked['atlases'][owner]
        for channel in ('base','orm'):
            saved=item[channel]
            target=expected[channel]
            require(bool(saved)==bool(target) and (not saved or saved['sha256']==target['sha256']
                    and saved['layer']==layer and saved['stored']=='relative'), 'texture routing differs after reopen')
    if args.packed_preview:
        group=bpy.data.collections.new('DAPS Preview '+base.name)
        bpy.context.scene.collection.children.link(group)
        for col in list(model.users_collection):
            col.objects.unlink(model)
        group.objects.link(model)
        model.hide_render=True
        for image in bpy.data.images:
            if image.source=='FILE' and image.users and image.filepath and not image.packed_file:
                image.pack()
        preview=save_reopen(model,args.out/'preview.blend')
        now=model_facts(preview)
        equal_sampling(now,facts)
        require(preview.hide_render and all(t['stored']=='packed' for m in now['materials']
                for t in (m['base'],m['orm']) if t), 'preview must be packed and viewport only')
    return dict(schema='daps.uv.build.1', status='needs_visual_review',signoff=None,
                model=facts,layer=layer,proof_id=receipt,layout_sha256=checked['layout_sha256'],
                checked_sha256=sha(args.checked),reopened=True,files=file_hashes(args.out))
