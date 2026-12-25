"""Read-only handback of a separated head and body projected on orthographic reference sheets."""
from pathlib import Path
from fit_contract import CHILD, file_hash, need, number, is_hash, read

SCHEMA='daps.stature-fit.1'
PENDING=['art_direction','character_identity','full_motion','host_engine','redistribution']


def metric(x,limit=float('inf')):
    return number(x) and 0.<=x<=limit


def count(x):
    return type(x) is int and x>0


def validate(data,e):
    need(data['schema']==SCHEMA and data['child']==CHILD and data['status']=='needs_visual_review'
         and data['signoff'] is None and data['unverified']==PENDING,'review state')
    plan,saved,c=e['plan'],e['source'],e['reopen']
    need(c['status']==data['status'] and c['signoff'] is None,'reopen state')
    need(plan.get('fit_target')=='body' and
         plan['source']==saved['source']==c['source']==data['input_sha256']
         and saved['candidate']==c['candidate']==data['candidate_sha256']!=plan['source'],'wrong revision')
    need(is_hash(c['profile']) and saved['plan']==c['profile'] and is_hash(c['track'])
         and saved['track']==c['track'],'plan or pose changed')
    need(isinstance(plan['references'],dict) and plan['references'] and
         all(is_hash(d) for d in plan['references'].values()),'source sheets')
    need(number(plan['mm_per_px']) and plan['mm_per_px']>0 and plan['cal']['foot']>plan['cal']['chin']>plan['cal']['crown'],'registration')
    need(len(set(c['meshes']))==len(c['meshes'])==2 and c['meshes']==saved['meshes']==e['scope']['projected_meshes'],
         'expected only the measured head and body')
    raw=saved['before']
    need(raw==c['raw']==c['reopened'],'author data changed')
    for tag in ('head','body'):
        m=raw[tag]
        need(count(m['vertices']) and count(m['shape_keys']) and
             all(is_hash(m[k]) for k in ('uv','topology','weights','basis','materials','shape','modifiers')),
             'incomplete source mesh')
    need(raw['images'] and all(is_hash(v) for v in raw['images'].values()) and
         all(is_hash(raw[k]) for k in ('skeleton','eye_bones','curves','body_cage','face_cage','neck_drivers','facial_action')),
         'missing original rig or images')
    materials=e['surfaces']
    view=materials['view']
    need(view==saved['view'] and view['mode']=='MATERIAL' and view['wire'] is False
         and view['fallback']=='TEXTURE' and view['areas'] and view['active']
         and set(view['active'].values())<=set(raw['images']),'check the initial Blender material display')
    match=materials['matched']
    need(materials['source']==c['source'] and materials['candidate']==c['candidate']
         and materials['meshes']==c['meshes']==sorted(match['mesh']) and match['packed']==raw['images'],
         'surface check for a different mesh or texture')
    for role,obj in e['scope']['objects'].items():
        info=match['mesh'][obj]
        need(info['uv']==raw[role]['uv'] and info['assignment']==raw[role]['materials']
             and info['weights']==raw[role]['weights'] and info['topology']==raw[role]['topology']
             and info['slots'] and all(is_hash(m['shader']) for m in info['slots']),'surface changes')
    need(set(e['scope']['objects'])=={'head','body'} and sorted(e['scope']['objects'].values())==c['meshes'],
         'unknown projected mesh')
    need(e['scope']['characters']==1 and e['scope']['rebind_count']==0 and e['scope']['reference_only'] is True,
         'not an independent body measurement')
    need(metric(c['armature_error_mm'],.01) and metric(c['solved_error_mm'],.01) and
         count(c['distortion']['sampled']) and c['distortion']['flips']==[] and c['distortion']['area_percentiles'][0]>0,
         'invalid pose, collapsed or reversed faces')
    checks=c['checks']
    values=[x['profile'] for x in checks]
    need(len(checks)>=3 and values==sorted(set(values)) and values[0]==0 and values[-1]==100,'missing profile endpoints')
    for item in checks:
        need(all(number(item[k]) and item[k]>0 for k in ('height_mm','span_mm')) and
             number(item['floor_mm']) and abs(item['floor_mm'])<=.1 and metric(item['head_mm'],.01)
             and metric(item['gap_mm'],.01),'ground, face or socket moved')
    n=0
    for k in ('leg','arm','trunk'):
        held=plan['hold'][k]
        need(held and len({x[0] for x in held})==len(held)
             and not {x[0] for x in held}.intersection(x[1] for x in plan[k]),'holdout on fitted row')
        n+=sum(len(x)-1 for x in held)
    base=c['registered'][e['scope']['source_preset']]
    for step in (base,c['skeleton_only'],c['hold']):
        need(step['n']==n and n>0 and metric(step['rms']) and metric(step['worst']) and step['rms']<=step['worst'],
             'inconsistent error measurement')
        for k in ('leg','arm','trunk'):
            need([v[0] for v in step[k]['at']]==[v[0] for v in plan['hold'][k]],'different reference positions')
    need(c['interpolation'] and all(len(a)==4 and 0<a[0]<100 and a[0] not in values
         and all(metric(v,.1) for v in a[1:]) for a in c['interpolation']),'unchecked slider interpolation')
    need(set(c['nod'])=={'0','1'} and c['nod']['0']['frames']==c['nod']['1']['frames'],'dynamic comparison')
    for m in c['nod'].values():
        need(count(m['frames']) and metric(m['gap_mm'],.01) and metric(m['normal_deg'],.2)
             and metric(m['peak_mm'],.01),'dynamic rim or head')
    need(len(e['web'])==2 and {w['renderer'] for w in e['web']}=={'gl','cpu'},'preview renderers')
    for w in e['web']:
        display=w['materials']
        need(w['textures']==raw['images'] and display['default']=='native' and display['reversible'] is True
             and len(display['regions'])>=2,'preview texture or material switch mismatch')
        need(w['candidate']==c['candidate'] and w['mesh']==[raw[k]['vertices'] for k in ('body','head')]
             and w['finite'] is True and w['gap']==0 and w['normal']==0 and w['outline'] is True
             and w['samples']>=len(checks) and count(w['count']) and w['offline'] is True,'different geometry or open seam')
        need(len(w['endpoints'])==2 and all(number(v) and abs(v-q)<.01 for v,q in
             zip(w['endpoints'],[base['rms'],c['hold']['rms']])),'preview metrics')


def handback(report,source,candidate):
    need(candidate is not None,'supply a separate body candidate')
    report,source,candidate=(Path(p).resolve(strict=True) for p in (report,source,candidate))
    need(source.suffix.lower()==candidate.suffix.lower()=='.blend' and not source.samefile(candidate),'independent .blend files')
    data=read(report)
    try:
        from fit_scope import validate_receipt
        need(data.get('fit_scope',{}).get('task')=='base-stature', 'body fit scope required')
        validate_receipt(data['fit_scope'],source,candidate,'body')
        need(file_hash(source)==data['input_sha256'] and file_hash(candidate)==data['candidate_sha256'],'file mismatch')
        files=data['files']
        need(isinstance(files,dict) and len(files)==2 and set(files)=={data['evidence'],data['preview']}
             and data['evidence'].endswith('.json') and data['preview'].endswith('.html'),'attachments')
        for name,sha in files.items():
            need(isinstance(name,str) and name==name.strip() and name==Path(name).name and is_hash(sha)
                 and not any(c in name for c in ('/',':','\\','\0')),'invalid attachment')
            path=report.parent/name
            need(path!=report and path.resolve()==path and path.is_file() and file_hash(path)==sha,'attachment changed')
        evidence=read(report.parent/data['evidence'])
        validate(data,evidence)
        need(data['fit_scope']['active_object']==evidence['scope']['objects']['body'] and
             data['fit_scope']['protected_object']==evidence['scope']['objects']['head'],
             'stature scope swapped or omitted the measured head/body')
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError('incomplete stature report') from exc
    return dict(parent='daps',child=CHILD,status=data['status'],signoff=None,execution='review_only',
                fit_target='body',fit_scope_schema='daps.fit-scope.1',
                input_sha256=data['input_sha256'],candidate_sha256=data['candidate_sha256'],
                checked_report_sha256=file_hash(report),verified_files=len(files),characters=1,
                meshes=evidence['scope']['projected_meshes'],samples=len(evidence['reopen']['checks']),unverified=PENDING)
