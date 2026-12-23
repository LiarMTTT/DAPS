"""Read-only, explicit-anchor comparison of two saved Blender meshes.

Run with background Blender, --factory-startup and --disable-autoexec.  This
does not transfer shape keys, weights, or vertices and never saves a .blend.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def vec(v):
    return tuple(float(x) for x in v)


def distance(a, b):
    return math.dist(a, b)


def difference(a, b):
    return tuple(x - y for x, y in zip(a, b))


def weighted(a, d, factor):
    return tuple(x + factor * y for x, y in zip(a, d))


def collect(path, object_name):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    ob = bpy.data.objects.get(object_name)
    if ob is None or ob.type != 'MESH':
        raise ValueError('mesh object missing: ' + object_name)
    mesh = ob.data
    keys = mesh.shape_keys
    blocks = list(keys.key_blocks) if keys else []
    bases = [vec(v.co) for v in mesh.vertices]
    key_data = {k.name: [vec(v.co) for v in k.data] for k in blocks}
    key_meta = {k.name: {
        'relative_key': k.relative_key.name if k.relative_key else None,
        'vertex_group': k.vertex_group,
        'slider_min': float(k.slider_min),
        'slider_max': float(k.slider_max),
        'value': float(k.value),
        'mute': bool(k.mute),
        'interpolation': k.interpolation,
        'vertex_count': len(k.data),
    } for k in blocks}
    groups = {g.index: g.name for g in ob.vertex_groups}
    weights = []
    for v in mesh.vertices:
        weights.append({groups[g.group]: float(g.weight) for g in v.groups if g.group in groups})
    armatures = []
    for m in ob.modifiers:
        if m.type == 'ARMATURE':
            target = m.object
            armatures.append({
                'modifier': m.name,
                'target': target.name if target else None,
                'use_vertex_groups': bool(m.use_vertex_groups),
                'vertex_group': m.vertex_group, 'invert_vertex_group': bool(m.invert_vertex_group),
                'preserve_volume': bool(m.use_deform_preserve_volume),
                'viewport': bool(m.show_viewport), 'render': bool(m.show_render),
                'use_bone_envelopes': bool(m.use_bone_envelopes),
                'bones': {b.name: {'parent': b.parent.name if b.parent else None,
                                   'use_deform': bool(b.use_deform),
                                   'head': vec(b.head_local), 'tail': vec(b.tail_local),
                                   'matrix_local': [list(row) for row in b.matrix_local]}
                          for b in target.data.bones} if target and target.type == 'ARMATURE' else None,
                'target_matrix_world': [list(row) for row in target.matrix_world] if target else None,
            })
    drivers = []
    if keys and keys.animation_data:
        drivers = [f.data_path for f in keys.animation_data.drivers]
    return {
        'object': ob.name,
        'vertex_count': len(bases),
        'relative_keys': bool(keys.use_relative) if keys else None,
        'basis': bases,
        'key_data': key_data,
        'keys': key_meta,
        'groups': sorted(groups.values()),
        'weights': weights,
        'armatures': armatures,
        'drivers': drivers,
        'object_parent': ob.parent.name if ob.parent else None,
        'object_parent_type': ob.parent_type,
        'matrix_world': [list(row) for row in ob.matrix_world],
    }


def load_anchors(path, src_count, dst_count):
    if path is None:
        return [], []
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or not isinstance(data.get('anchors'), list):
        raise ValueError('anchors file requires an anchors array')
    anchors = []
    source_used = set()
    candidate_used = set()
    labels = set()
    for item in data['anchors']:
        if not isinstance(item, dict):
            raise ValueError('anchor entry must be an object')
        a, b, name = item.get('source_vertex'), item.get('candidate_vertex'), item.get('name')
        if type(a) is not int or type(b) is not int or not isinstance(name, str) or not name.strip():
            raise ValueError('anchor requires name and integer source_vertex/candidate_vertex')
        if not (0 <= a < src_count and 0 <= b < dst_count):
            raise ValueError('anchor vertex index out of range: ' + name)
        if a in source_used or b in candidate_used or name in labels:
            raise ValueError('duplicate anchor name or vertex mapping: ' + name)
        source_used.add(a)
        candidate_used.add(b)
        labels.add(name)
        anchors.append({'name': name, 'source_vertex': a, 'candidate_vertex': b})
    combinations = data.get('combinations', [])
    if not isinstance(combinations, list):
        raise ValueError('combinations must be an array')
    combo_names = set()
    for item in combinations:
        if not isinstance(item, dict) or not isinstance(item.get('name'),str) or not isinstance(item.get('values'),dict):
            raise ValueError('combination requires name and values object')
        if not item['name'].strip() or item['name'] in combo_names or not item['values']:
            raise ValueError('each combination needs a distinct name and nonempty values')
        combo_names.add(item['name'])
        if not all(isinstance(k,str) and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
                   for k,v in item['values'].items()):
            raise ValueError('combination values must be finite numbers')
    return anchors, combinations


def delta(model, key, index):
    ref = model['keys'][key]['relative_key']
    return difference(model['key_data'][key][index], model['key_data'][ref][index])


def effective_delta(model, key, index):
    group = model['keys'][key]['vertex_group']
    weight = model['weights'][index].get(group,0.0) if group else 1.0
    return tuple(x*weight for x in delta(model,key,index))


def compare(src, dst, anchors, combinations, position_tol, delta_tol, angle_tol, weight_tol):
    issues = []
    gaps = []
    samples = []

    def issue(kind, **fields):
        issues.append({'kind': kind, **fields})

    def gap(kind, **fields):
        gaps.append({'kind': kind, **fields})

    if src['relative_keys'] != dst['relative_keys']:
        issue('relative_keys_changed', source=src['relative_keys'], candidate=dst['relative_keys'])
    if src['relative_keys'] is False or dst['relative_keys'] is False:
        gap('absolute_shape_keys_unsupported')
    for key in sorted(set(src['keys']) - set(dst['keys'])):
        issue('missing_key', key=key)
    for key in sorted(set(dst['keys']) - set(src['keys'])):
        issue('added_key', key=key)
    for key in sorted(set(src['keys']) & set(dst['keys'])):
        for field in ('relative_key', 'vertex_group', 'slider_min', 'slider_max', 'value',
                      'mute', 'interpolation'):
            a, b = src['keys'][key][field], dst['keys'][key][field]
            if isinstance(a, float):
                changed = not math.isclose(a, b, abs_tol=1e-6)
            else:
                changed = a != b
            if changed:
                issue('key_property_changed', key=key, field=field, source=a, candidate=b)
    if src['groups'] != dst['groups']:
        issue('vertex_groups_changed', source=src['groups'], candidate=dst['groups'])
    if src['armatures'] != dst['armatures']:
        issue('armature_binding_changed', source=src['armatures'], candidate=dst['armatures'])
    if src['armatures'] or dst['armatures']:
        gap('posed_rig_deformation_not_evaluated')
    for field in ('object_parent', 'object_parent_type'):
        if src[field] != dst[field]:
            issue('object_parent_changed', field=field, source=src[field], candidate=dst[field])
    if any(abs(float(a)-float(b)) > position_tol for ra, rb in zip(src['matrix_world'], dst['matrix_world']) for a, b in zip(ra, rb)):
        issue('object_transform_changed')
    if src['drivers'] != dst['drivers']:
        issue('shape_key_drivers_changed', source=src['drivers'], candidate=dst['drivers'])
    if src['drivers'] or dst['drivers']:
        gap('driven_shape_key_evaluation_not_performed')
    for side, model in (('source',src),('candidate',dst)):
        for name, meta in model['keys'].items():
            if meta['vertex_group'] and meta['vertex_group'] not in model['groups']:
                gap('missing_key_mask', side=side, key=name, group=meta['vertex_group'])
    if not anchors:
        gap('no_explicit_anchor_mapping')
    source_indices = {a['source_vertex'] for a in anchors}
    candidate_indices = {a['candidate_vertex'] for a in anchors}
    if len(source_indices) != src['vertex_count'] or len(candidate_indices) != dst['vertex_count']:
        gap('unmapped_vertices', source_unmapped=src['vertex_count']-len(source_indices),
            candidate_unmapped=dst['vertex_count']-len(candidate_indices))
    for anchor in anchors:
        name, i, j = anchor['name'], anchor['source_vertex'], anchor['candidate_vertex']
        basis_error = distance(src['basis'][i], dst['basis'][j])
        if basis_error > position_tol:
            issue('basis_position_changed', anchor=name, distance=basis_error)
        all_groups = set(src['weights'][i]) | set(dst['weights'][j])
        for group in sorted(all_groups):
            w1 = src['weights'][i].get(group, 0.0)
            w2 = dst['weights'][j].get(group, 0.0)
            if abs(w1-w2) > weight_tol:
                issue('weight_changed', anchor=name, group=group, source=w1, candidate=w2)
    comparable = [k for k in src['keys'] if k in dst['keys'] and
                  src['keys'][k]['relative_key'] in src['key_data'] and
                  dst['keys'][k]['relative_key'] in dst['key_data']]
    if src['relative_keys'] and dst['relative_keys']:
        for key in comparable:
            for anchor in anchors:
                i, j = anchor['source_vertex'], anchor['candidate_vertex']
                d1, d2 = delta(src, key, i), delta(dst, key, j)
                m1, m2 = math.dist(d1, (0, 0, 0)), math.dist(d2, (0, 0, 0))
                err = distance(d1, d2)
                angle = None
                if m1 > delta_tol and m2 > delta_tol:
                    angle = math.degrees(math.acos(max(-1.0, min(1.0, sum(x*y for x,y in zip(d1,d2))/(m1*m2)))))
                if err > delta_tol or (angle is not None and angle > angle_tol):
                    issue('key_delta_changed', key=key, anchor=anchor['name'],
                          source_delta=d1, candidate_delta=d2, source_magnitude=m1,
                          candidate_magnitude=m2, vector_error=err, angle_deg=angle)
                # Both key displacement and final position are checked at zero, half,
                # and the authored slider limits.  No nearest-point correspondence.
                factors = sorted(set((0.0, 0.5, 1.0, float(src['keys'][key]['slider_min']),
                                      float(src['keys'][key]['slider_max']))))
                for factor in factors:
                    p1 = weighted(src['basis'][i], effective_delta(src,key,i), factor)
                    p2 = weighted(dst['basis'][j], effective_delta(dst,key,j), factor)
                    position_error = distance(p1, p2)
                    sample = {'key': key, 'anchor': anchor['name'], 'factor': factor,
                              'source_position': p1, 'candidate_position': p2,
                              'source_delta': d1, 'candidate_delta': d2,
                              'source_delta_magnitude': m1, 'candidate_delta_magnitude': m2,
                              'delta_angle_deg': angle,
                              'position_error': position_error, 'delta_error': err * abs(factor)}
                    samples.append(sample)
                    if position_error > position_tol:
                        issue('key_sample_position_changed', **sample)
        # Author-selected meaningful combinations. Do not infer combinations
        # from key names, which may describe any body part.
        if len(comparable) > 2 and not combinations:
            gap('key_combinations_not_specified')
        for combo in combinations:
            names = combo['values']
            if any(k not in comparable for k in names):
                gap('combination_key_unavailable', combination=combo['name'], keys=list(names))
                continue
            for anchor in anchors:
                i, j = anchor['source_vertex'], anchor['candidate_vertex']
                a, b = src['basis'][i], dst['basis'][j]
                for key, factor in names.items():
                    a = weighted(a,effective_delta(src,key,i),factor)
                    b = weighted(b,effective_delta(dst,key,j),factor)
                error = distance(a,b)
                samples.append({'combination':combo['name'],'anchor':anchor['name'],
                                'source_position':a,'candidate_position':b,
                                'position_error':error,'values':names})
                if error > position_tol:
                    issue('key_combination_changed',combination=combo['name'],anchor=anchor['name'],
                          position_error=error,values=names)
    # Explicit anchors cannot establish quality elsewhere, including arbitrary
    # facial or other shape-key regions.  Report which moving vertices lack one.
    for side, model, covered in (('source',src,source_indices),('candidate',dst,candidate_indices)):
        if model['relative_keys']:
            for key in model['keys']:
                ref = model['keys'][key]['relative_key']
                if ref not in model['key_data']:
                    gap('missing_relative_key_data', side=side, key=key)
                    continue
                moving = sum(distance(delta(model,key,i),(0,0,0)) > delta_tol for i in range(model['vertex_count']))
                uncovered = sum(distance(delta(model,key,i),(0,0,0)) > delta_tol for i in range(model['vertex_count']) if i not in covered)
                if uncovered:
                    gap('moving_vertices_unmapped', side=side, key=key,
                        moving_vertices=moving, unmapped_moving_vertices=uncovered)
    if src['vertex_count'] != dst['vertex_count']:
        gap('different_vertex_counts', source=src['vertex_count'], candidate=dst['vertex_count'])
    status = 'fail' if issues else 'insufficient_evidence' if gaps else 'pass'
    return {'status': status, 'issues': issues, 'evidence_gaps': gaps,
            'anchors': anchors, 'samples': samples,
            'coverage': {'source_vertices': src['vertex_count'], 'candidate_vertices': dst['vertex_count'],
                         'mapped_anchors': len(anchors)}}


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--object', required=True)
    p.add_argument('--candidate-object')
    p.add_argument('--anchors', type=Path)
    p.add_argument('--position-tolerance', type=float, default=0.001)
    p.add_argument('--delta-tolerance', type=float, default=0.001)
    p.add_argument('--angle-tolerance-deg', type=float, default=5.0)
    p.add_argument('--weight-tolerance', type=float, default=0.01)
    args = p.parse_args(argv)
    if not bpy.app.background or '--factory-startup' not in sys.argv or '--disable-autoexec' not in sys.argv:
        raise RuntimeError('background Blender with --factory-startup --disable-autoexec required')
    if any(x < 0 or not math.isfinite(x) for x in (args.position_tolerance,args.delta_tolerance,args.angle_tolerance_deg,args.weight_tolerance)):
        raise ValueError('tolerances must be finite and nonnegative')
    source, candidate = args.source.resolve(strict=True), args.candidate.resolve(strict=True)
    if source == candidate or source.suffix.lower() != '.blend' or candidate.suffix.lower() != '.blend':
        raise ValueError('two distinct .blend files required')
    out = args.out.resolve()
    if out == source.parent or out == candidate.parent:
        raise ValueError('output must be an independent directory')
    anchor_path = args.anchors.resolve(strict=True) if args.anchors else None
    if anchor_path in (source,candidate):
        raise ValueError('invalid anchors path')
    source_hash,candidate_hash=digest(source),digest(candidate)
    anchor_hash=digest(anchor_path) if anchor_path else None
    src = collect(source,args.object)
    dst = collect(candidate,args.candidate_object or args.object)
    anchors, combinations = load_anchors(anchor_path,src['vertex_count'],dst['vertex_count'])
    result = compare(src,dst,anchors,combinations,args.position_tolerance,args.delta_tolerance,
                     args.angle_tolerance_deg,args.weight_tolerance)
    details = {k:result[k] for k in ('issues','evidence_gaps','anchors','samples','coverage')}
    if (source_hash,candidate_hash)!=(digest(source),digest(candidate)):
        raise ValueError('inputs changed during comparison')
    if anchor_path and anchor_hash!=digest(anchor_path):
        raise ValueError('anchors changed during comparison')
    out.mkdir(parents=True,exist_ok=False)
    details_file=out/'comparison.json'
    with details_file.open('x',encoding='utf8') as fp:
        json.dump(details,fp,ensure_ascii=False,indent=2,allow_nan=False)
    files = {'comparison.json': digest(details_file)}
    report = {'schema':'daps.keys.1', 'object':args.object,
              'candidate_object':args.candidate_object or args.object,
              'input_sha256':source_hash, 'candidate_sha256':candidate_hash, 'anchors_sha256':anchor_hash,
              'files':files, 'status':result['status'], 'signoff':None,
              'tolerances':{'position':args.position_tolerance,'delta':args.delta_tolerance,
                            'angle_deg':args.angle_tolerance_deg,'weight':args.weight_tolerance},
              **{k:v for k,v in result.items() if k != 'status'}}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'report':str(out/'report.json'),'status':report['status'],
                      'issues':len(report['issues']),'evidence_gaps':len(report['evidence_gaps'])}))


if __name__ == '__main__':
    if bpy.data.filepath:
        raise RuntimeError('start a fresh background Blender without a loaded file')
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    main(args)
