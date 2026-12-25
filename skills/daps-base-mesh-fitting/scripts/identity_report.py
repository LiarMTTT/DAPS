"""Read-only handback for a four-method head comparison on a preserved rig."""
from pathlib import Path
import re
from fit_contract import CHILD, read, need, file_hash, number

SCHEMA = 'daps.identity-fit.1'
PENDING = ['character_identity','art_direction','full_motion','host_engine','redistribution']
METHODS = ('cage','landmarks','surface','multiview')


def _digest(s):
    return isinstance(s, str) and re.fullmatch('[a-f0-9]{64}', s)


def _count(n):
    return type(n) is int and n > 0


def _metric(x):
    return number(x) and x >= 0.


def validate(data, evidence):
    need(data['schema']==SCHEMA and data['child']==CHILD and data['status']=='needs_visual_review'
         and data['signoff'] is None and data['unverified']==PENDING, 'manual review required')
    fit, original, check = evidence['methods'],evidence['source'],evidence['reopen']
    need(check['status']==data['status'] and check['signoff'] is None, 'invalid reopen state')
    need(data['input_sha256']==original['original']==check['original']==evidence['plan']['source_blend']
         and data['candidate_sha256']==original['output']==check['output']
         and original['original']!=original['output'], 'evidence is for a different revision')
    need(evidence['plan']['schema']=='daps.identity.1' and evidence['plan'].get('fit_target')=='head'
         and _digest(evidence['plan']['basis_sha256']),
         'missing basis identity')
    refs=evidence['plan']['references']
    need(isinstance(refs,dict) and refs and all(_digest(x) for x in refs.values()), 'reference hashes')
    need(check['packed'] is True and check['images'] and all(_digest(x) for x in check['images'].values()),
         'supply a self-contained, reopened candidate with verified images')
    need(original['before']==check['after'] and original['before'] and
         original['before'].keys()==check['measurements'].keys(), 'author data changed or missing sizes')
    need(set(fit)==set(METHODS)|{'source'} and original['method'] in METHODS, 'comparison is incomplete')
    need(_metric(original['install_seconds']) and _count(check['frames_per_body']), 'missing timing or frame check')
    poses=set(check['poses'])
    need({'neutral','half','blink','smile','ah','gazeL','gazeR','reset'}<=poses,'incomplete expression coverage')
    for size, row in check['measurements'].items():
        before=original['before'][size]
        for part in ('head','body'):
            mesh=before[part]
            need(all(_digest(mesh[k]) for k in ('uv','topology','weights','shape','basis','materials','modifiers'))
                 and _count(mesh['vertices']) and _count(mesh['shape_keys']), 'incomplete author data')
        need(all(_digest(before[k]) for k in ('skeleton','eye_bones','curves','body_cage')), 'binding fingerprints')
        need(before['head']['shape_keys']==row['keys'] and before['body']['shape_keys']==row['body_keys'],
             'shape key count changed')
        for key in ('off_mm','face_mm','body_mm','rim_mm','neck_gap_mm'):
            need(_metric(row[key]) and row[key]<=.01, 'identity lock or socket tolerance: '+key)
        need(_metric(row['normal_deg']) and row['normal_deg']<=.2, 'rim normal mismatch')
    for key,row in fit.items():
        if key!='source':
            need(_count(row['moved']) and _count(row['samples_grid']) and
                 _metric(row['min_det']) and row['min_det']>0. and
                 _metric(row['total_ms']) and _metric(row['solve_ms']) and row['total_ms']>=row['solve_ms'],
                 'invalid displacement field or timing')
        need(_metric(row['peak_rim_mm']) and row['peak_rim_mm']<=.01 and
             _count(row['mesh']['sampled']) and row['mesh']['inverted_normals']==0
             and row['mesh']['min_area_ratio']>0., 'unverified deformation')
        for role in ('base','joint','check'):
            item=row['observations'][role]
            need(_count(item['n']) and _metric(item['rms_px']) and _metric(item['peak_px'])
                 and item['peak_px']+1.e-9>=item['rms_px'] and
                 item['n']==fit['source']['observations'][role]['n'],'invalid or inconsistent observations')
        need(set(row['samples'])==poses and _metric(row['expression_ms']), 'pose coverage')
        for tag,sample in row['samples'].items():
            value=sample['peak_mm']
            need(_metric(value) and (value<=.01 if tag in ('neutral','reset') else value>0.),'pose or reset failed')
    need(evidence['scope']['characters']==1 and evidence['scope']['rebind_count']==0
         and evidence['scope']['manual_rebind_seconds']==0, 'report only covers one unchanged binding')


def handback(report,source,candidate):
    report=Path(report).resolve(strict=True)
    need(candidate is not None,'independent candidate required')
    source,candidate=Path(source).resolve(strict=True),Path(candidate).resolve(strict=True)
    need(source.suffix.lower()==candidate.suffix.lower()=='.blend' and source!=candidate,'independent .blend files')
    data=read(report)
    try:
        from fit_scope import validate_receipt
        need(data.get('fit_scope',{}).get('task')=='base-identity', 'head fit scope required')
        validate_receipt(data['fit_scope'],source,candidate,'head')
        need(file_hash(source)==data['input_sha256'] and file_hash(candidate)==data['candidate_sha256'],
             'wrong source or candidate')
        files=data['files']
        need(isinstance(files,dict) and set(files)=={data['evidence'],data['preview']}
             and data['evidence'].endswith('.json') and data['preview'].endswith('.html'),'unexpected comparison artifacts')
        for name,value in files.items():
            need(isinstance(name,str) and name==name.strip() and not any(s in name for s in (':','/','\\','\0'))
                 and name==Path(name).name and _digest(value),'invalid evidence name or digest')
            p=report.parent/name
            need(p!=report and p.resolve()==p and p.is_file() and file_hash(p)==value,
                 'evidence missing or changed: '+name)
        evidence=read(report.parent/data['evidence'])
        validate(data,evidence)
        need(data['fit_scope']['protected_object'] is not None and
             data['fit_scope']['protected_presence']=='present',
             'identity comparison omitted its matched body')
    except (TypeError,KeyError,AttributeError,IndexError) as e:
        raise ValueError('malformed identity handback') from e
    return dict(parent='daps',child=CHILD,status=data['status'],execution='review_only',signoff=None,
                fit_target='head',fit_scope_schema='daps.fit-scope.1',
                input_sha256=data['input_sha256'],candidate_sha256=data['candidate_sha256'],
                checked_report_sha256=file_hash(report),verified_files=len(files),characters=1,
                methods=list(METHODS),sizes=list(evidence['reopen']['measurements']),
                method=evidence['source']['method'],unverified=PENDING)
