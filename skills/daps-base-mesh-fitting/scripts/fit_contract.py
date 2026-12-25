"""Offline receipt verifier. Standard library only, no Blender or NumPy import."""
import hashlib
import json
import math
from pathlib import Path
import re

SCHEMA = 'daps.base-fit.1'
CHILD = 'daps-base-mesh-fitting'
ARTIFACTS = ('plan.json','source.json','landmarks.json','measurements.json','reopen.json')
UNVERIFIED = ('art_direction','full_motion','character_identity','redistribution','host_engine')
REQUIRED = ('A','B','C')
FACE_CONTROLS=('jaw','eyes','nose','mouth','brow','temple','eye_gap','chin','lip_z')
POSES=((0.,0.,0.,0.),(.5,0.,0.,0.),(1.,0.,0.,0.),(0.,.5,0.,0.),(0.,1.,0.,0.),
       (.5,.5,0.,0.),(1.,1.,0.,0.),(0.,0.,1.,0.),(0.,.5,1.,0.),(0.,0.,0.,-1.),
       (0.,0.,0.,1.),(.5,0.,0.,-1.),(.5,0.,1.,1.),(0.,0.,0.,0.))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def file_hash(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def unique(items):
    obj = dict(items)
    need(len(obj) == len(items), 'duplicate JSON key')
    return obj


def read(path):
    return json.loads(path.read_text('utf-8-sig'),object_pairs_hook=unique,
                      parse_constant=lambda token: fail('nonfinite number '+token))


def fail(msg):
    raise ValueError(msg)


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def is_hash(value):
    return isinstance(value,str) and bool(re.fullmatch('[0-9a-f]{64}',value))


def fields(d, allowed, required, where):
    need(isinstance(d,dict) and set(required)<=d.keys()<=set(allowed), 'unexpected or missing fields: '+where)


CENTERS={'pelvis':'Hips','spine':'Spine','chest':'Chest','neck':'Neck','head':'Head'}
LIMBS={'shoulder':'UpperArm','elbow':'LowerArm','wrist':'Hand','hip':'UpperLeg',
       'knee':'LowerLeg','ankle':'Foot','toe':'Toe'}
MANDATORY=set(CENTERS)|{k+'.'+side for k in LIMBS for side in ('L','R')}


def draft(info):
    """Suggest only unique exact bone names. Unresolved values deliberately fail validation."""
    names=set(info['bones'])
    def choose(alternatives):
        matches=names.intersection(alternatives)
        return next(iter(matches)) if len(matches)==1 else None
    anchors={k:choose([n,k]) for k,n in CENTERS.items()}
    for side in ('L','R'):
        for k,n in LIMBS.items():
            labels=[n] if k!='toe' else ['Toe','Toes']
            candidates={q for label in labels for q in (label+'.'+side,label+'_'+side,side+'_'+label)}
            anchors[k+'.'+side]=choose(candidates)
    return dict(schema='daps.fit.plan.1',source_sha256=info['source_sha256'],object=info['object'],
                rig=info['rig'],fit_target='body',landmarks=anchors,allow_keys=[],head_profile='neutral',
                variants=[dict(id='B',height_cm=None,heads=None,keys={})])


def validate_plan(plan):
    core = ('schema','source_sha256','object','rig','fit_target','landmarks','allow_keys','variants')
    fields(plan, core+('muted_links','companion_color','neck_seed','head_profile','neck_share'), core, 'plan')
    from fit_scope import require_target
    need(require_target('base-fit',plan['fit_target'])=='body',
         'this no-head body study supports fit_target=body only')
    need(plan.get('head_profile','neutral')=='neutral',
         'body fit cannot select or reshape a calibration head')
    share=plan.get('neck_share',{})
    need(isinstance(share,dict) and all(n in ('left','right','up','down','combined')
         and number(x) and 0<=x<=1 for n,x in share.items()),'invalid neck rotation fraction')
    need(plan['schema']=='daps.fit.plan.1' and is_hash(plan['source_sha256']), 'pin the original .blend SHA-256')
    need(all(isinstance(plan[n],str) and plan[n].strip() for n in ('object','rig')), 'exact object and rig required')
    need(isinstance(plan['landmarks'],dict) and MANDATORY<=plan['landmarks'].keys()
         and all(isinstance(x,str) and x.strip() for x in plan['landmarks'].values())
         and len(set(plan['landmarks'].values()))==len(plan['landmarks']), 'expected distinct explicit landmarks')
    allowed=plan['allow_keys']
    need(isinstance(allowed,list) and all(isinstance(n,str) and n.strip() and n!='Basis' for n in allowed)
         and len(set(allowed))==len(allowed), 'invalid shape list')
    links=plan.get('muted_links',[])
    need(links==[], 'preserve all native constraints')
    if 'companion_color' in plan:
        q=plan['companion_color']
        fields(q,('file','slot','sha256','uv'),('file','slot','sha256','uv'),'colour image')
        need(all(isinstance(x,str) and x for x in q.values()) and is_hash(q['sha256'])
             and Path(q['file']).name==q['file'] and ':' not in q['file'] and '\\' not in q['file']
             and Path(q['file']).suffix.lower()=='.png','invalid companion image')
    if 'neck_seed' in plan:
        need(type(plan['neck_seed']) is int and plan['neck_seed']>=0, 'expected vertex id')
    rows=plan['variants']
    need(isinstance(rows,list) and 1<=len(rows)<=24,'expected one to 24 studies')
    names=set()
    for row in rows:
        req=('id','height_cm','heads','keys')
        fields(row,req+('targets_cm','face','cage'),req,'variant')
        label=row['id']
        need(isinstance(label,str) and re.fullmatch('[A-Z][A-Z0-9_]{0,11}',label) and label not in names,'variant id')
        names.add(label)
        need(number(row['height_cm']) and 40<=row['height_cm']<=300 and number(row['heads'])
             and 4<=row['heads']<=11, 'height / head scale outside prototype')
        keys=row['keys']
        need(isinstance(keys,dict) and set(keys)<=set(allowed) and all(number(x) and 0<=x<=1 for x in keys.values()),
             'unlisted or invalid shape key')
        for key in ('targets_cm','face','cage'):
            need(isinstance(row.get(key,{}),dict),'invalid control block')
        need(not row.get('face',{}), 'body fit cannot carry face controls')
        need(all(k in ('ankle_z','knee_z','hip_z','shoulder_z','shoulder_x','elbow_x','wrist_x','hip_x')
                 and number(v) and .01<=v<=row['height_cm']*1.5 for k,v in row.get('targets_cm',{}).items()),
             'invalid joint measurement')
        need(all(k in ('lower','seat','waist','ribs','upper') and isinstance(v,list) and len(v)==2 and
                 all(number(x) and .8<=x<=1.22 for x in v) for k,v in row.get('cage',{}).items()),'invalid cage')
    if set(REQUIRED)<=names:
        trio=[row for row in rows if row['id'] in REQUIRED]
        for k in ('height_cm','heads','targets_cm','face'):
            need(len({json.dumps(s.get(k,{}),sort_keys=True) for s in trio})==1,'A/B/C must share height, joints and face')
    return rows


def validate_reports(plan, src, lines, measurements, checked):
    rows=validate_plan(plan)
    names={r['id'] for r in rows}
    need(src['input_sha256']==plan['source_sha256'] and src['object']==plan['object'] and src['rig']==plan['rig'],
         'source identity mismatch')
    need(src['bone_mapping']==plan['landmarks'] and src['muted_links']==plan.get('muted_links',[]), 'different joint mapping')
    keys=('topology','uv','weights','basis','keys','armature','appearance','original_appearance','native_rig','native_skin')
    need(src.get('head_scope')=='in_memory_measurement_only' and isinstance(src.get('material_slots'),list)
         and isinstance(src.get('textures'),dict),'missing source appearance record')
    need(src.get('companion_color')==plan.get('companion_color'),'unexpected companion map')
    if 'companion_color' in plan:
        choice=plan['companion_color']
        need(src['textures'][choice['file']]==dict(kind='file',sha256=choice['sha256']) and
             choice['slot'] in src['material_slots'] and choice['uv'] in src['uv_names'],'companion map mismatch')
    else:
        need(src['appearance']==src['original_appearance'],'unexpected material change')
    for name,im in src['textures'].items():
        need(name==Path(name).name and name not in ('','.','..') and ':' not in name
             and im['kind'] in ('file','packed') and is_hash(im['sha256']),'invalid image record')
    need(all(is_hash(src[k]) for k in keys) and src['vertices']>0 and len(src['neck'])>=8,'invalid source manifest')
    need(len(set(src['neck']))==len(src['neck']) and all(type(i) is int and 0<=i<src['vertices'] for i in src['neck']),
         'invalid neck ring')
    need(names==lines.keys()==measurements.keys()==checked.keys(),'missing or extra studies')
    for spec in rows:
        label=spec['id']
        m,c,marks=measurements[label],checked[label],lines[label]
        need(m['id']==label and m['recipe']==spec and m['topology']==src['topology'] and m['uv']==src['uv']
             and m['weights']==src['weights'] and m['appearance']==src['appearance']==c['appearance'], 'source data changed')
        need(c['native_rig']==src['native_rig'] and c['native_skin']==src['native_skin'] and
             c['joint_space']==('projected_static' if spec.get('targets_cm') else 'object_uniform'),'native bind mismatch')
        need(m['body_sha256']==c['body_sha256'] and m['head_sha256']==c['head_sha256'] and
             is_hash(m['body_sha256']) and is_hash(m['head_sha256']),'reopened coordinates differ')
        need(c['pose']=='REST' and c['uv']==src['uv'] and c['weights']==src['weights'] and
             c['topology']==src['topology'] and c['shape_count']==len(src['shape_names'])
             and c['bones']==src['bones'], 'missing retained data')
        need(set(marks['joints_m'])==set(plan['landmarks']) and marks['neck']==src['neck'] and
             all(isinstance(p,list) and len(p)==3 and all(number(x) for x in p) for p in marks['joints_m'].values()),
             'joint records differ')
        for limb in LIMBS:
            left,right=(marks['joints_m'][limb+'.'+side] for side in ('L','R'))
            need(left[0]>0>right[0],'unexpected joint side')
            for key,v in [(limb+'_z',50*(left[2]+right[2])),(limb+'_x',50*(left[0]-right[0]))]:
                if key in m['joints_cm']:
                    need(abs(m['joints_cm'][key]-v)<.0001,'joint record differs from centres')
        for k in ('height_cm','floor_cm','seam_mm','locked_mm','target_mm','cage_mm','bone_mm','key_mm','head_key_mm'):
            need(number(c[k]),'invalid result '+k)
        need(abs(c['height_cm']-spec['height_cm'])<.005 and abs(c['floor_cm'])<.005 and
             abs(m['height_cm']-c['height_cm'])<.005, 'height or floor drift')
        for key in ('seam_mm','locked_mm','target_mm','cage_mm','bone_mm','key_mm','head_key_mm'):
            need(0<=c[key]<.05,'reopen tolerance exceeded: '+key)
        need(0<m['locked_count']<=src['vertices'] and m['cage_points']==63 and m['strain']['collapsed']==0 and
             m['strain']['normal_turns']==0, 'invalid edit region or folded patch')
        need(m['strain']['tested']>0 and m['strain']['tested']+m['strain']['baseline_degenerate']==src['triangles']
             and is_hash(m['head_topology']) and is_hash(m['face_free_sha256']),'incomplete study evidence')
        surface=m['surfaces']
        need(len(surface['new_tests'])==len(surface['body_new']) and
             surface['body_source']+len(surface['body_new'])-surface['body_resolved']==surface['body_study'],
             'inconsistent contact evidence')
        for row,pair in zip(surface['new_tests'],surface['body_new']):
            need(tuple(row['faces'])==tuple(pair) and row['current']==row['original']=='coincident_vertex',
                 'inspect an introduced surface intersection on a separate copy')
        face=surface['expressions']
        need([(s['blink'],s['mouth'],s['smile'],s['gaze']) for s in face]==list(POSES),
             'unexpected expression coverage')
        need(m['head_profile']==plan.get('head_profile','neutral') and is_hash(m['head_uv']) and
             m['head_uv']==c['head_uv'] and m['atlas']['min_area']>0 and 0<m['atlas']['coverage']<1 and
             face[7]['max_delta_mm']>0 and face[9]['max_delta_mm']>0 and face[10]['max_delta_mm']>0,
             'head profile, UV or expression missing')
        need(all(all(x[k]==0 for k in ('contacts','cross','turns','collapsed')) and
                 number(x['expected_mm']) and 0<=x['expected_mm']<.005 for x in face)
             and face[2]['max_delta_mm']>0 and face[4]['max_delta_mm']>0 and face[-1]['max_delta_mm']<.001,
             'head topology, movement or reset failed')
        for key, val in spec.get('targets_cm',{}).items():
            need(abs(m['joints_cm'][key]-val)<.005,'incorrect joint measurement')
        samples=m['neck_motion']
        exercised=['rest','left','right','up','down','shrug','combined','reset']
        need([x['name'] for x in samples] in (exercised,exercised[:5]+exercised[6:]), 'neck test incomplete')
        for x in samples:
            expected={'rest':(0,0),'left':(35,0),'right':(-35,0),'up':(0,-16),'down':(0,22),
                      'shrug':(0,0),'combined':(26,16),'reset':(0,0)}
            need((x['yaw'],x['pitch'])==expected[x['name']] and
                 x['shrug']==({'shrug':10,'combined':8}.get(x['name'],0) if len(samples)==8 else 0),
                 'changed neck exercise')
            need(x['neck_share']==plan.get('neck_share',{}).get(x['name'],.32) and
                 0<=x['seam_mm']<.05 and 0<=x['orient_error_deg']<.1 and
                 x['head_contacts']==x['mixed']==x['nearby_new']==x['collapsed']==0 and
                 x['neck_area']['normal_turns']==x['neck_area']['collapsed']==0,
                 'check neck pose '+label+'/'+x['name']+' for contacts, fold, seam or axis drift')
        need(samples[1]['head_travel_mm']>0 and max(samples[-1][k] for k in ('head_travel_mm','body_travel_mm'))<.01,
             'neck did not move or return to rest')
        regions={'seat','waist','ribs'}|{k+'.'+s for k in ('biceps','elbow','wrist','thigh','knee','ankle') for s in ('L','R')}
        need({'eye.L.upper','eye.L.lower','eye.R.upper','eye.R.lower','ear.L','ear.R','mouth.upper','mouth.lower',
              'jaw','neck','brow_to_nose'}<=marks['face'].keys() and len(marks['face']['neck']['ids'])==len(src['neck'])
             and all(len(v['ids'])>=2 and len(set(v['ids']))==len(v['ids']) and v['direction']
                     and all(type(i) is int and i>=0 for i in v['ids']) for v in marks['face'].values()),
             'incomplete head landmarks')
        need(len(marks['face'])>=12 and set(marks['sections'])==regions and
             marks['sections'].keys()==m['sections'].keys(), 'incomplete surface landmarks')
        for name, trace in marks['sections'].items():
            need(len(trace)>=5 and len({(s[0],s[1]) for s in trace})==len(trace)
                 and all(type(a)==type(b)==int and 0<=a<b<src['vertices'] and number(t) and 0<=t<=1 for a,b,t in trace),
                 'invalid section samples')
            info=m['sections'][name]
            need(info['count']==len(trace) and all(number(info[v]) and info[v]>0
                 for v in ('first_cm','second_cm','length_cm','area_cm2')), 'invalid section')
    if set(REQUIRED)<=names:
        need(len({checked[i]['body_sha256'] for i in REQUIRED})==3,'trio contains duplicate geometry')
        need(len({measurements[i]['face_free_sha256'] for i in REQUIRED})==1,'face changed with body preset')
    need(len({measurements[i]['head_topology'] for i in names})==1,'head connectivity changed')
    need(len({measurements[i]['head_uv'] for i in names})==1,'head atlas changed')


def handback(report, source, candidate):
    data=read(report)
    fields(data,('schema','child','status','signoff','blender','input_sha256','candidate_sha256','files','unverified','fit_scope'),
           ('schema','child','status','signoff','blender','input_sha256','candidate_sha256','files','unverified','fit_scope'),'report')
    need(candidate and source.resolve()!=candidate.resolve() and
         source.suffix.lower()==candidate.suffix.lower()=='.blend','supply independent .blend files')
    need(data['schema']==SCHEMA and data['child']==CHILD and data['status']=='needs_visual_review'
         and data['signoff'] is None and data['unverified']==list(UNVERIFIED), 'unexpected review status')
    need(data['input_sha256']==file_hash(source) and data['candidate_sha256']==file_hash(candidate),'input or candidate changed')
    from fit_scope import validate_receipt
    need(data['fit_scope'].get('task')=='base-fit' and
         data['fit_scope'].get('mode')=='body_study', 'body study scope required')
    fit_target=validate_receipt(data['fit_scope'],source,candidate,'body')
    entries=data['files']
    need(isinstance(entries,dict) and set(entries)==set(ARTIFACTS),'wrong evidence files')
    folder=report.resolve().parent
    payload=[]
    for name in ARTIFACTS:
        path=folder/name
        need(path.resolve()==path and path.is_file() and file_hash(path)==entries[name],'evidence missing or changed: '+name)
        payload.append(read(path))
    need(payload[0]['source_sha256']==data['input_sha256'],'plan changed')
    validate_reports(*payload)
    scope=data['fit_scope']
    if scope.get('mode')=='body_study':
        build_path=folder/'scope.build.json'
        need(build_path.resolve()==build_path and build_path.is_file() and
             file_hash(build_path)==scope['build_sha256'], 'body fit build fingerprint missing')
        build=read(build_path)
        need(build['before']==scope['before'] and build['after']==scope['after'] and
             scope['active_objects']==[row['id']+'.Body' for row in payload[0]['variants']] and
             scope['regions']['neck']==payload[1]['neck'],
             'body fit scope differs from saved plan or source')
        need(set(scope['metrics'])==set(payload[4]) and
             all(scope['metrics'][name]['locked_mm']==payload[4][name]['locked_mm'] and
                 scope['metrics'][name]['sampled_vertices']==payload[1]['vertices']
                 for name in scope['metrics']), 'body fit scope differs from reopened measurements')
    for name,im in payload[1]['textures'].items():
        if im['kind']=='file':
            texture=source.resolve().parent/name
            need(texture==texture.resolve() and texture.is_file() and file_hash(texture)==im['sha256'],
                 'missing or changed original image: '+name)
    return dict(parent='daps',child=CHILD,status=data['status'],execution='review_only',signoff=None,
                fit_target=fit_target,fit_scope_schema='daps.fit-scope.1',
                verified_files=len(entries),checked_report_sha256=file_hash(report),input_sha256=data['input_sha256'],
                candidate_sha256=data['candidate_sha256'],studies=len(payload[3]),unverified=data['unverified'])
