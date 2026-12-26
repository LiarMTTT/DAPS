"""Reconcile two immutable mesh assessments, control-cage flow and optional pose evidence."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from decision import decide, need, report_text


def read(path):
    def unique(pairs):
        need(len(dict(pairs)) == len(pairs), 'duplicate field in ' + path.name)
        return dict(pairs)
    return json.loads(path.read_text('utf-8-sig'), object_pairs_hook=unique)


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def assessment(folder, meta, scope):
    receipt = read(folder/'report.json')
    files = {'metrics.json', 'decision.json', 'brief.json', '评估报告.md'}
    need(receipt['schema'] == 'daps.assessment.1' and receipt['status'] == 'recommendation_only'
         and receipt['signoff'] is None and set(receipt['files']) == files and
         all(sha(folder/k) == receipt['files'][k] for k in files), 'assessment artifacts changed')
    metrics, brief, result = (read(folder/k) for k in ('metrics.json','brief.json','decision.json'))
    need(receipt['input_sha256'] == metrics['input_sha256'] == meta['sha256']
         and receipt['objects'] == [meta['object']] == [o['object'] for o in metrics['objects']]
         and metrics['frame'] == meta['frame'], 'wrong source, frame or object')
    need(brief.get('topology_scope',scope) == scope, 'local/full scope mismatch')
    need(result == decide(metrics,brief) and receipt['action'] == result['action']
         and report_text(metrics,brief,result) == (folder/'评估报告.md').read_text('utf8'),
         'stale assessment, repeat with matching rules')
    return metrics['objects'][0], result, brief


def changes(before, after):
    # Do not compare raw vertex indices or affected counts across different cages.
    loss, key_changes, risks = {}, [], []
    for k, values in before['dependencies'].items():
        def items(seq):
            return Counter(tuple(v) if isinstance(v,list) else v for v in seq)
        lost = items(values) - items(after['dependencies'][k])
        if lost:
            loss[k] = sorted(lost.elements())
    for k in ('modifiers','protection'):
        lost = Counter(before[k]) - Counter(after[k])
        if lost:
            loss[k] = sorted(lost.elements())
    current = {k['name']:k for k in after['shape_keys']}
    for old in before['shape_keys']:
        label = old['name']
        new = current.get(label)
        if not new or (not old['empty'] and new['empty']):
            loss.setdefault('keys_missing_or_emptied', []).append(label)
            continue
        if (old['parent'],old['vertex_group']) != (new['parent'],new['vertex_group']):
            key_changes.append(label)
        for field in ('normal_flip_candidates','collapse_candidates'):
            x,y = ((k['quality'] or {}).get(field) for k in (old,new))
            if x != y:
                risks.append(dict(key=label,metric=field,before=x,after=y))
    return dict(missing_or_remapped=loss,changed_key_parent_or_mask=key_changes,
                isolated_key_candidate_changes=risks)


def motion(joint, flow):
    need(joint['schema'] == 'daps.topology.joints.1' and joint['writes_mesh'] is False
         and joint['signoff'] is None and 0 <= joint['max_bone_matrix_difference'] <= 1e-5,
         'invalid joint report or bone mismatch')
    a,b = joint['source'],joint['candidate']
    for row, meta in [(a,flow['high']),(b,flow['base'])]:
        need(all(row[k] == meta[k] for k in ('sha256','frame','object'))
             and row['units'] == [meta['units'],meta['scale_length']], 'pose evidence mismatch')
    poses = a['poses']
    need(poses and poses.keys() == b['poses'].keys() and joint['regions'], 'unmatched poses')
    ranking, untested = [], []
    for region in joint['regions']:
        points = []
        for name,src in poses.items():
            x,y = src['regions'][region],b['poses'][name]['regions'][region]
            if max(x['max_travel'],y['max_travel']) <= 1e-6:
                continue
            u,v = x['peak'],y['peak']
            diff = v['pose_deg'] - u['pose_deg']
            inc = y['largest_change']['change_deg'] - x['largest_change']['change_deg']
            need(math.isfinite(diff) and math.isfinite(inc), 'nonfinite angle')
            points.append(dict(pose=name,peak_delta=diff,change_delta=inc,
                peaks=[u['pose_deg'],v['pose_deg']],p95=[x['p95_deg'],y['p95_deg']],
                candidate_peak_edge=v['edge'],candidate_change_edge=y['largest_change']['edge'],
                candidate_peak_rest=v['rest_deg'],travel=[x['max_travel'],y['max_travel']]))
        if not points:
            untested.append(region)
            continue
        ranking.append(dict(region=region,records_with_travel=len(points),
            max_peak_delta=max(points,key=lambda v:v['peak_delta']),
            min_peak_delta=min(points,key=lambda v:v['peak_delta']),
            max_change_delta=max(points,key=lambda v:v['change_delta'])))
    ranking.sort(key=lambda v:-v['max_peak_delta']['peak_delta'])
    return dict(pose_table=joint['poses_sha256'],records=len(poses),regions=len(joint['regions']),
                warnings=joint['warnings'],no_travel=untested,by_region=ranking)


def review(source, candidate, flow, joint, scope):
    need(scope in ('full','local') and flow['schema']=='daps.topology.flow.1'
         and flow['writes_mesh'] is False and flow['signoff'] is None and
         flow['status']==('blocked' if flow['blockers'] else 'needs_review'), 'invalid scope or flow report')
    before, left, intent = assessment(source,flow['high'],scope)
    after, right, goal = assessment(candidate,flow['base'],scope)
    need(all(intent.get(k)==goal.get(k) for k in ('purpose','target','motions','triangle_budget')),
         'different purpose, target, motions or budget')
    need(intent.get('motion_areas',{}).keys()==goal.get('motion_areas',{}).keys()
         and all(areas.get(before['object']) == goal['motion_areas'][key].get(after['object'])
                 for key,areas in intent.get('motion_areas',{}).items()),'different motion coverage')
    for row,side,meta in [(before,'source',flow['high']), (after,'candidate',flow['base'])]:
        scan = row.get('flow')
        need(scan and scan['boxes']==flow['spec'].get('regions',[]) and scan['saved_shape']==flow['saved_shape']
             and scan['info']=={k:v for k,v in meta.items() if k!='sha256'}
             and all(scan[k]==flow['limits'][k] for k in ('angle_deviation','area_ratio')),
             'repeat both assessments with the same --flow-spec, pose, layers and thresholds')
        need(scan['regions']==[dict(name=r['name'],layer=r['layer'],stats=r[side]) for r in flow['regions']],
             'region statistics mismatch')
    diff = changes(before,after)
    blocks = list(flow['blockers'])
    blocks.extend('dependency:'+k for k in diff['missing_or_remapped'])
    blocks.extend('new_defect:'+k for k,n in after['defects'].items() if n>before['defects'].get(k,0))
    if 'evaluated_surface_empty_or_invalid' in after['warnings']:
        blocks.append('invalid_evaluated_surface')
    pending = ['inspect_original_issues_and_neighbors','detail_and_silhouette','weights_uv_and_drivers',
               'undeclared_interfaces','continuous_motion_and_shading']
    if not flow['joins']:
        pending.append('declare_retained_interfaces_or_document_why_none')
    if not joint:
        pending.append('no_joint_comparison')
    if not all(row.get('topology_scope') for row in (intent,goal)):
        pending.append('confirm_scope_against_original_briefs')
    if not any(z.get('improve') for z in flow['spec']['regions']):
        pending.append('no_declared_improvement_goal')
    if not any(z.get('guard') for z in flow['spec']['regions']):
        pending.append('no_declared_neighbor_guard')
    def summary(x,d):
        return dict(object=x['object'],faces=x['base']['faces'],keys=len(x['shape_keys']),
                    warnings=x['warnings'],action=d['action'],motion_evidence_missing=d['components'][0]['missing'])
    rows = [dict(name=r['name'],layer=r['layer'],skew_faces=[r[k]['angle_faces'] for k in ('source','candidate')],
                 same_skew_corner_sets=r['same_skew_corner_sets'],increased=r['increased']) for r in flow['regions']]
    return dict(schema='daps.assessment.review.1',scope=scope,source=summary(before,left),
                candidate=summary(after,right),inputs=[flow[k]['sha256'] for k in ('high','base')],
                dependencies=diff,regions=rows,joins=flow['joins'],motion=motion(joint,flow) if joint else None,
                blockers=blocks,unverified=pending,status='blocked' if blocks else 'needs_review',
                writes_mesh=False,signoff=None)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('source',type=Path)
    p.add_argument('candidate',type=Path)
    p.add_argument('--flow',type=Path,required=True)
    p.add_argument('--joint',type=Path)
    p.add_argument('--scope',choices=['full','local'],required=True)
    p.add_argument('--report',type=Path,required=True)
    args=p.parse_args()
    need(not args.report.exists() and args.report.suffix.lower()=='.json','choose a new JSON output')
    result=review(args.source,args.candidate,read(args.flow),read(args.joint) if args.joint else None,args.scope)
    result['evidence_sha256']={k:sha(v) for k,v in [('flow',args.flow),('joint',args.joint),
        ('before',args.source/'report.json'),('after',args.candidate/'report.json')] if v}
    body=json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)
    with args.report.open('x',encoding='utf8') as f:
        f.write(body+'\n')
    print(result['status'],len(result['blockers']),'blockers, no signoff')


if __name__=='__main__':
    main()
