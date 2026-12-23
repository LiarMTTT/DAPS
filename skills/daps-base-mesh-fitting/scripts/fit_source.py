"""Read a pinned neutral character library without appending its scene or using pose results."""
from pathlib import Path
import sys, os, hashlib, json
import bpy
import numpy as np
from fit_contract import need, file_hash, validate_plan
from fit_math import digest, directed_boundary, LANDMARKS, Fit
from fit_head import make_head, profile


def sha_struct(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,
                                    separators=(',',':')).encode('utf8')).hexdigest()


def coords(items, prop='co', width=3, dtype=np.float32):
    out=np.empty((len(items),width),dtype)
    items.foreach_get(prop,out.ravel())
    return out


def faces(mesh):
    return [tuple(p.vertices) for p in mesh.polygons]


def mesh_identity(obj, original_groups=None):
    m=obj.data
    uv=sha_struct([(layer.name,digest(coords(layer.data,'uv',2))) for layer in m.uv_layers])
    topology=digest(coords(m.edges,'vertices',2,np.int32),coords(m.loops,'vertex_index',1,np.int32),
                    coords(m.polygons,'loop_start',1,np.int32),coords(m.polygons,'loop_total',1,np.int32))
    groups=[(g.name,g.lock_weight) for g in obj.vertex_groups]
    if original_groups is None:
        original_groups=len(groups)
    weights=sha_struct([groups[:original_groups],
                        [[(g.group,g.weight) for g in v.groups if g.group<original_groups] for v in m.vertices]])
    return dict(uv=uv,topology=topology,weights=weights)


def load_template(path, names):
    need(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
         'run Blender in background with --disable-autoexec')
    need(path.suffix.lower()=='.blend' and path.is_file(),'expected a local .blend')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    prefs=bpy.context.preferences.filepaths
    prefs.save_version=0
    prefs.file_preview_type='NONE'
    if os.environ.get('TEMP'):
        prefs.temporary_directory=os.environ['TEMP']
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        need(set(names)<=set(src.objects),'check exact source object names')
        dst.objects=list(names)
    out=list(dst.objects)
    need([o.name for o in out]==names and all(not o.library and not o.data.library for o in out)
         and all(Path(lib.filepath).resolve()==path.resolve() for lib in bpy.data.libraries),
         'unexpected linked data or duplicate object: '+str([(o.name,bool(o.library)) for o in out]))
    need(not bpy.data.texts and not any(x.type=='SCRIPT' for x in bpy.data.node_groups),'embedded scripts are not supported')
    return out


def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        return dict(source_sha256=file_hash(path),objects=list(src.objects),meshes=list(src.meshes),
                    rigs=list(src.armatures),texts=list(src.texts))


def details(path, obj_name, rig_name):
    obj,rig=load_template(path,[obj_name,rig_name])
    need(obj.type=='MESH' and rig.type=='ARMATURE','expected mesh and armature')
    m=obj.data
    return dict(source_sha256=file_hash(path),object=obj.name,rig=rig.name,vertices=len(m.vertices),
                shape_names=list(m.shape_keys.key_blocks.keys()) if m.shape_keys else [],
                bones=list(rig.data.bones.keys()),constraints=[[b.name,c.name,c.type] for b in rig.pose.bones for c in b.constraints],
                modifiers=[[s.name,s.type] for s in obj.modifiers], **mesh_identity(obj))


class Source:
    def __init__(self,path,plan):
        validate_plan(plan)
        need(file_hash(path)==plan['source_sha256'],'input file has changed')
        self.plan=plan
        self.obj,self.rig=load_template(path,[plan['object'],plan['rig']])
        o,arm=self.obj,self.rig
        need(o.type=='MESH' and arm.type=='ARMATURE' and o.parent in (None,arm),'unsupported object hierarchy')
        for obj in (o,arm):
            need(not obj.constraints and not obj.library and np.allclose(np.array(obj.matrix_world),np.eye(4),atol=1e-6)
                 and np.allclose(np.array(obj.matrix_basis),np.eye(4),atol=1e-6),'need neutral object transforms, metres, +Z up')
        mods=[m for m in o.modifiers if m.type=='ARMATURE' and m.object==arm]
        need(len(mods)==1 and len(o.modifiers)>=1 and all(m.type=='ARMATURE' and m.object in (None,arm)
             for m in o.modifiers) and mods[0].use_vertex_groups,'requires one effective armature and no other modifiers')
        need(not any(x.animation_data and x.animation_data.drivers for x in
                     (o,o.data,o.data.shape_keys,arm,arm.data) if x),'drivers require a prior reviewed neutral copy')
        need(all(not c.target or c.target==arm for b in arm.pose.bones for c in b.constraints if hasattr(c,'target')),
             'external constraint target')
        m=o.data
        keys=m.shape_keys
        need(not keys or (keys.use_relative and all(k.relative_key==keys.reference_key and not k.vertex_group
             and not k.mute for k in keys.key_blocks)), 'need independent unmasked Basis-relative shapes')
        need('FIT.envelope' not in o.vertex_groups,'reserved vertex group name')
        self.keys={k.name:coords(k.data).astype(float) for k in keys.key_blocks} if keys else {}
        self.basis=coords(m.vertices).astype(float)
        if keys:
            need(keys.reference_key.name=='Basis' and np.array_equal(self.basis,self.keys['Basis']), 'unexpected key reference')
        need(set(plan['allow_keys'])<=set(self.keys),'unknown source shape')
        for variant in plan['variants']:
            for name,value in variant['keys'].items():
                key=keys.key_blocks[name]
                need(key.slider_min<=value<=key.slider_max,'shape outside authored range')
        self.faces=faces(m)
        self.tri=coords(m.loop_triangles,'vertices',3,np.int32)
        self.neck=directed_boundary(self.basis,self.faces,plan.get('neck_seed'))
        self.bones={b.name:np.array([b.head_local[:],b.tail_local[:]],float) for b in arm.data.bones}
        self.axes={b.name:np.array(b.matrix_local.to_3x3())[:,2].copy() for b in arm.data.bones}
        mapping=plan['landmarks']
        need(set(LANDMARKS)<=mapping.keys() and set(mapping.values())<=self.bones.keys(),'required bone names missing')
        self.anchors={k:self.bones[v][0] for k,v in mapping.items()}
        self.original_groups=len(o.vertex_groups)
        from fit_appearance import collect, fingerprint, connect_companion
        from fit_binding import native_rig,native_skin
        original=fingerprint(o)
        if plan.get('companion_color'):
            connect_companion(o,path.parent,plan['companion_color'])
        self.input_folder=path.parent
        self.info=dict(input_sha256=plan['source_sha256'],object=o.name,mesh=m.name,rig=arm.name,
                       original_appearance=original,companion_color=plan.get('companion_color'),
                       native_rig=native_rig(arm),native_skin=native_skin(o,arm),
                       appearance=fingerprint(o),textures=collect(o,path.parent),
                       material_slots=[x.name for x in o.material_slots],head_scope='in_memory_measurement_only',
                       vertices=len(self.basis),faces=len(m.polygons),triangles=len(self.tri),neck=self.neck,
                       axis='+X character left / -Y front / +Z up',unit='m',pose='rest',mirror='both sides supplied',
                       basis=digest(self.basis),keys=sha_struct({k:digest(x) for k,x in self.keys.items()}),
                       shape_names=list(self.keys),uv_names=list(m.uv_layers.keys()),groups=self.original_groups,
                       armature=sha_struct([(b.name,b.parent.name if b.parent else None,self.bones[b.name].tolist(),
                                             self.axes[b.name].tolist()) for b in arm.data.bones]),
                       bone_mapping=mapping,bones=len(self.bones),rest_m={k:v.tolist() for k,v in self.anchors.items()},
                       muted_links=plan.get('muted_links',[]), empty_armature_slots=len(o.modifiers)-1,
                       actions_omitted=[x.name for x in (o,arm,m,keys) if x and x.animation_data and x.animation_data.action],
                       **mesh_identity(o))


class Study:
    def __init__(self,source,recipe,full=True):
        self.recipe=recipe
        self.name=recipe['id']
        v=source.basis.copy()
        for key, weight in recipe['keys'].items():
            v+=(source.keys[key]-source.basis)*weight
        need(np.isfinite(v).all(),'invalid source')
        self.rest=v
        self.fit=fit=Fit(v,source.neck,source.anchors,recipe)
        self.staged=fit.map(v)
        self.basis=fit.map(source.basis)
        # Transform each authored shape. Distribute any nonlinear combination residual over active keys only.
        self.keys={}
        if full:
            for name,raw in source.keys.items():
                if name=='Basis':
                    self.keys[name]=self.basis
                else:
                    z=fit.map(raw)
                    self.keys[name]=z
            mix=self.basis.copy()
            for name,w in recipe['keys'].items():
                mix+=w*(self.keys[name]-self.basis)
            if recipe['keys'] and np.max(np.abs(mix-self.staged))>1e-10:
                denom=sum(w*w for w in recipe['keys'].values())
                for name,w in recipe['keys'].items():
                    self.keys[name]+=(self.staged-mix)*(w/denom)
        self.bones={k:fit.map(z) for k,z in source.bones.items()}
        self.center,self.dims,self.factors,self.mask,self.body=fit.cage_spec(self.staged)
        need(np.all(self.mask[source.neck]==0), 'cage touched neck')
        self.raw_height=float(v[:,2].max()-fit.floor)
        self.profile=source.plan.get('head_profile','neutral')
        config=profile(self.profile,recipe.get('face',{}))
        def head(blink=0.,open_=0.,smile=0.,gaze=0.,atlas=None):
            return make_head(self.body[source.neck],fit.height,fit.head,config,blink,open_,
                             source.basis[source.neck]*fit.scale,smile=smile,gaze=gaze,uv_out=atlas)
        uv=[]
        h,self.head_faces,self.slots,self.marks,self.crown=head(atlas=uv)
        self.head_uv=uv[0]
        self.head=h
        self.head_keys=({'Basis':h,'Blink':head(1.)[0],'MouthOpen':head(0.,1.)[0],
                         'Smile':head(smile=1.)[0],'Look.L':head(gaze=1.)[0],'Look.R':head(gaze=-1.)[0]}
                        if full else {'Basis':h})
        self.head_neck=self.marks['neck']['ids']
        self.face_free=digest(np.round(np.delete(h,self.head_neck,axis=0)-h[self.crown],7).astype('<f4'))
        need(np.isfinite(self.body).all() and np.isfinite(h).all(),'fit produced nonfinite samples')
