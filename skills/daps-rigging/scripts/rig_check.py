"""Read-only Blender FK rig checks for two saved meshes with the same rest topology and UV.
Each control is probed in background memory, never saved back to the supplied files.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Matrix, Quaternion
from rig_contract import need, digest, checksum, profile_limits, summarize
from bind_copy import roll_reference


def bulk(seq, key, width=1, dtype='<i4'):
    a = np.empty(len(seq)*width, dtype=dtype)
    seq.foreach_get(key,a)
    return a.reshape(-1,width) if width>1 else a


def mesh_signature(ob):
    mesh = ob.data
    need(not mesh.shape_keys, 'shape keys require separate mapping and retest')
    h = hashlib.sha256()
    for row in [bulk(mesh.vertices,'co',3,'<f4'), bulk(mesh.edges,'vertices',2),
                bulk(mesh.edges,'use_seam',1,bool), bulk(mesh.edges,'use_edge_sharp',1,bool),
                bulk(mesh.loops,'vertex_index'), bulk(mesh.polygons,'loop_start'),
                bulk(mesh.polygons,'material_index'),bulk(mesh.polygons,'use_smooth',1,bool)]:
        h.update(len(row).to_bytes(8,'little'))
        h.update(row.tobytes())
    for layer in mesh.uv_layers:
        h.update(bulk(layer.uv,'vector',2,'<f4').tobytes())
        pins = bulk(layer.pin,'value',1,bool) if len(layer.pin) else np.zeros(len(mesh.loops),bool)
        h.update(pins.tobytes())
    h.update(checksum([mesh.uv_layers.active_index,list(mesh.uv_layers.keys()),
                       [m.name for m in ob.material_slots]]).encode())
    return h.hexdigest()


def open_mesh(path, profile):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    ob = scene.objects.get(profile['object'])
    need(ob and ob.type=='MESH' and len(ob.data.vertices)==profile['vertices'], 'wrong mesh or vertex count')
    return scene,ob


def unit(ob):
    need(np.max(np.abs(np.asarray(ob.matrix_world)-np.eye(4))) < 1.e-6,
         'expected identity object transforms')


def positions(ob):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    unit(ev)
    return bulk(ev.data.vertices,'co',3,'<f4').astype(float)


def collect(ob, ctrl, rig, profile):
    need(len(ob.modifiers)==1, 'expected a single armature modifier')
    mod = ob.modifiers[0]
    need(mod.type=='ARMATURE' and mod.object==rig and mod.show_viewport and mod.show_render
         and mod.use_vertex_groups and not mod.use_bone_envelopes and not mod.use_deform_preserve_volume
         and not mod.vertex_group, 'unexpected deformation stack')
    need(ctrl.animation_data and ctrl.animation_data.action and not ctrl.animation_data.nla_tracks
         and not ctrl.animation_data.drivers, 'require an explicit FK test action without NLA or drivers')
    bones = profile['bones']
    names = {x['name'] for x in bones}
    deform = {x['name'] for x in bones if x['role']=='deform'}
    for arm in (ctrl,rig):
        unit(arm)
        need(arm.type=='ARMATURE' and arm.data.pose_position=='POSE' and names==set(arm.data.bones.keys()),
             'missing or unlisted bones')
        for spec in bones:
            name = spec['name']
            b = arm.data.bones[name]
            parent = b.parent.name if b.parent else None
            need(parent==spec['parent'] and b.use_deform==(arm==rig and name in deform), 'bone role or parent changed')
            need(b.get('daps_side',spec['side'])==spec['side'] and
                 spec['group'] in {collection.name for collection in b.collections},
                 'bone side or collection changed: '+name)
            need(np.allclose(b.head_local,spec['head'],atol=1.e-6,rtol=0) and
                 np.allclose(b.tail_local,spec['tail'],atol=1.e-6,rtol=0),'joint position changed')
            reference = roll_reference(spec)
            # The declared roll reference is in armature space, not the parent's local basis.
            direction = (b.tail_local-b.head_local).normalized()
            projected = (reference-reference.dot(direction)*direction).normalized()
            actual_z = b.matrix_local.to_3x3().col[2].normalized()
            need(actual_z.dot(projected)>.99999, 'bone roll changed: '+name)
            pb = arm.pose.bones[name]
            if arm==ctrl:
                need(not pb.constraints, 'this probe expects independent FK controls')
            else:
                need(len(pb.constraints)==1, 'missing or extra constraint')
                c = pb.constraints[0]
                need(c.type=='COPY_TRANSFORMS' and c.target==ctrl and c.subtarget==name and
                     c.owner_space==c.target_space=='WORLD' and not c.mute and c.influence==1.
                     and c.mix_mode=='REPLACE', 'control mapping or constraint space changed')
    groups = {g.index:g.name for g in ob.vertex_groups if g.name in deform}
    values = [{groups[g.group]:float(g.weight) for g in v.groups if g.group in groups and g.weight>0}
              for v in ob.data.vertices]
    return values


def snapshot(arm):
    ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    unit(ev)
    return np.array([np.asarray(ev.pose.bones[name].matrix) for name in sorted(ev.data.bones.keys())])


def sample(scene,ob,ctrl,rig,profile,rest):
    first,last = profile['first'],profile['last']
    need(scene.frame_start==first and scene.frame_end==last and
         abs(scene.render.fps/scene.render.fps_base-profile['fps'])<1e-5, 'timeline changed')
    frames = []
    for f in range(first,last+1):
        scene.frame_set(f)
        xyz = positions(ob)
        need(xyz.shape==rest.shape and np.isfinite(xyz).all(),'invalid evaluated geometry')
        delta = np.linalg.norm(xyz-rest,axis=1)
        hold = {}
        for item in profile['holds']:
            if item['start']<=f<=item['end']:
                ids = item['vertices']
                if item.get('mode')=='floor':
                    hold[item['name']] = max(0.,item['z']-float(xyz[ids,2].min()))
                else:
                    hold[item['name']] = float(delta[ids].max())
        driver = float(abs(snapshot(ctrl)-snapshot(rig)).max())
        frames.append(dict(frame=f,motion=float(delta.max()),driver_error=driver,holds=hold))
    return frames


def probes(scene,ob,ctrl,profile,weights):
    # Discard animation only in this throwaway process, after sampling the original motion.
    scene.frame_set(profile['first'])
    ctrl.animation_data_clear()
    for pb in ctrl.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
        pb.rotation_mode = 'QUATERNION'
    bpy.context.view_layer.update()
    start = positions(ob)
    ids = {b.name:set() for b in ctrl.data.bones}
    for i,row in enumerate(weights):
        for name in row:
            ids[name].add(i)
    results = {}
    for b in ctrl.data.bones:
        pb = ctrl.pose.bones[b.name]
        selected = np.zeros(len(start),bool)
        for linked in [b,*b.children_recursive]:
            selected[list(ids[linked.name])] = True
        pb.rotation_quaternion = Quaternion((0.,0.,1.),.13)
        bpy.context.view_layer.update()
        delta = np.linalg.norm(positions(ob)-start,axis=1)
        affected = delta>profile['tolerance']
        results[b.name] = dict(affected=int(selected.sum()), moved=int(affected.sum()),
                               unrelated=int((affected&~selected).sum()), peak=float(delta.max()))
        pb.matrix_basis = Matrix.Identity(4)
    return results


def evaluate(source,candidate,profile):
    profile_limits(profile)
    for p,k in [(source,'input_sha256'),(candidate,'candidate_sha256')]:
        need(p.suffix.lower()=='.blend' and digest(p)==profile[k],'wrong blend version')
    _,ob = open_mesh(source,profile)
    source_mesh = mesh_signature(ob)
    scene,ob = open_mesh(candidate,profile)
    scene.frame_set(profile['first'])
    target_mesh = mesh_signature(ob)
    need(source_mesh==target_mesh, 'topology, rest coordinates, material assignment or UV changed')
    ctrl,rig = (scene.objects.get(profile[k]) for k in ('controller','armature'))
    need(ctrl and rig, 'missing rig or control object')
    weights = collect(ob,ctrl,rig,profile)
    rest = bulk(ob.data.vertices,'co',3,'<f4').astype(float)
    frames = sample(scene,ob,ctrl,rig,profile,rest)
    joints = probes(scene,ob,ctrl,profile,weights)
    need(digest(source)==profile['input_sha256'] and digest(candidate)==profile['candidate_sha256'],
         'inputs changed during validation')
    return dict(schema='daps.rig.samples.1',profile_sha256=checksum(profile),rest_mesh_sha256=source_mesh,
                candidate_mesh_sha256=target_mesh,weights=weights,frames=frames,probes=joints,signoff=None)


def main():
    need(bpy.app.background and not bpy.data.filepath and '--' in sys.argv and
         all(flag in sys.argv for flag in ['--factory-startup','--disable-autoexec','--offline-mode']),
         'run a separate offline Blender process with factory settings and autoexec off')
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ('source','candidate','profile','out'):
        ap.add_argument(arg,type=Path)
    opt = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = opt.out.absolute()
    need(not folder.exists() and folder.resolve()==folder,'choose a new real output path')
    profile = json.loads(opt.profile.read_text('utf8'))
    result = evaluate(opt.source.resolve(strict=True),opt.candidate.resolve(strict=True),profile)
    summary = summarize(result,profile)
    folder.mkdir(exist_ok=False,parents=True)
    files = {}
    for name,data in [('profile.json',profile),('samples.json',result)]:
        path = folder/name
        with path.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(data,fp,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        files[name] = digest(path)
    report = {k:profile[k] for k in ('object','input_sha256','candidate_sha256')}
    report.update(schema='daps.rig.1',summary=summary,status=summary['status'],signoff=None,files=files)
    with (folder/'report.json').open('x',encoding='utf8',newline='\n') as fp:
        json.dump(report,fp,ensure_ascii=False,allow_nan=False,indent=2)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    main()
