"""Read-only motion evidence. Units are the chosen project scale, frame ranges include both ends."""
import math
import json
import hashlib
from pathlib import Path


def need(ok,reason):
    if not ok:raise ValueError(reason)


def number(x):return type(x) in (int,float) and math.isfinite(x)
def vec(x):return isinstance(x,list) and len(x)==3 and all(number(q) for q in x)


def digest(file):
    with Path(file).open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()


def identity(v):
    return isinstance(v,str) and len(v)==64 and all(x in '0123456789abcdef'for x in v)


def differences(points):
    return [[x-y for x,y in zip(a,b)] for a,b in zip(points[1:],points)]


def acceleration(points,rate):
    steps=differences(points)
    values=[math.hypot(*row)*rate**2 for row in differences(steps)]
    return dict(peak=max(values),frame=values.index(max(values))+2,
                rms=math.sqrt(sum(v*v for v in values)/len(values)))


def verify_plan(data,plan):
    spec=plan['preset']
    need(plan['schema']=='daps.motion.profile.1' and plan['signoff'] is None
         and spec['schema']=='daps.skeleton-profile.1' and spec['profile']=='animation'
         and spec['signoff'] is None,'wrong motion plan')
    need(spec['source_sha256']==data['input_sha256'] and spec['candidate_sha256']==data['candidate_sha256']
         and spec['object']==data['object'] and spec['action']==data['action']
         and spec['controller']==data['controller'] and spec['armature']==data['armature']
         and spec['frames']==len(data['samples']) and spec['fps']==data['fps'],'wrong action or files')
    need(len(spec['controls'])==4,'wrong IK controls')
    for t in spec['controls']:
        side=t['tip'][-2:]
        arm=t['tip'].startswith('hand.')
        need(side in ['.L','.R'] and t['tip']==('hand' if arm else 'foot')+side
             and t['upper']==('upper_arm' if arm else 'thigh')+side
             and t['lower']==('forearm' if arm else 'shin')+side
             and t['goal']=='IK_'+t['tip'] and t['pole']==('Pole_elbow' if arm else 'Pole_knee')+side,
             'unexpected control mapping')
    need({t['tip'] for t in spec['controls']}==set(data['samples'][0]['chains']),'chain mismatch')
    for key in ('support','floor','weight_changes','influence_cap','tolerance','solver_tolerance'):
        need(plan[key]==data[key],'motion settings or weights changed: '+key)
    for key in ('support','weight_changes'):
        ids=data[key]
        need(isinstance(ids,list) and all(type(i) is int and 0<=i<data['vertex_count'] for i in ids)
             and len(ids)==len(set(ids)),'invalid vertex list')
    need(data['support'] and number(data['floor']) and type(data['influence_cap']) is int and
         1<=data['max_influences']<=data['influence_cap'],'bad floor or skin')


def summarize(data,plan):
    need(data['schema']=='daps.motion.samples.1' and data['signoff'] is None,'unexpected motion sample')
    verify_plan(data,plan)
    need(identity(data['input_sha256']) and identity(data['candidate_sha256']) and
         data['input_sha256']!=data['candidate_sha256'],'missing or identical files')
    need(identity(data['rest']) and data['rest']==data['mesh'],'static mesh or UV mismatch')
    frames=data['samples'];hz=data['fps'];eps=data['tolerance']
    need(number(hz) and hz>0 and len(frames)>=3 and number(eps) and 0<eps<=.001,'bad rate, duration or tolerance')
    need(number(data['solver_tolerance']) and eps<=data['solver_tolerance']<=.001,'invalid solver tolerance')
    need(data['knots'] and data['knots'][0]==1 and data['knots'][-1]==len(frames)
         and all(type(i) is int and 1<=i<=len(frames) for i in data['knots'])
         and sorted(set(data['knots']))==data['knots'] and len(data['knots'])<len(frames),'invalid curve knots')
    need(all(type(data[k]) is int and data[k]>0 for k in ['channels','native_keys','vertex_count']),'invalid counts')
    need(type(data['bezier_channels']) is int and 0<=data['bezier_channels']<=data['channels']
         and data['native_keys']>=data['channels'],'invalid curve types')
    heads={k:[]for k in ('hand.L','hand.R','foot.L','foot.R')}
    issues={};peak={}
    def flag(k,f):
        value=issues.setdefault(k,dict(first=f,total=0))
        value['total']+=1
    def add(k,v,f,limit=None):
        need(number(v) and v>=0,'invalid error measurement')
        if k not in peak or v>peak[k]['value']:peak[k]=dict(frame=f,value=v)
        if limit is not None and v>limit:flag(k,f)
    if data['bezier_channels']!=data['channels']:flag('non_bezier',1)
    for f,row in enumerate(frames,1):
        need(type(row['frame']) is int and row['frame']==f,'missing or repeated frame')
        need(set(row['chains'])==set(heads),'missing chain')
        for k,link in row['chains'].items():
            need(all(vec(link[j])for j in ['root','joint','end','target','pole','actual']),'invalid transform')
            need(len(link['lengths'])==2 and all(number(x) and x>0 for x in link['lengths']),'invalid length')
            a,b=link['lengths'];r=math.dist(link['root'],link['target'])
            need(link['lengths']==frames[0]['chains'][k]['lengths'],'changing bind length')
            axis=[u-v for u,v in zip(link['target'],link['root'])]
            pole=[u-v for u,v in zip(link['pole'],link['root'])]
            proj=sum(x*y for x,y in zip(axis,pole))/max(r*math.hypot(*pole),1.e-20)
            if min(r,math.hypot(*pole))<eps or abs(proj)>.999999:flag('pole_plane',f)
            add('unreachable',max(0.,r-a-b,abs(a-b)-r),f,eps)
            add('length_change',max(abs(math.dist(link['root'],link['joint'])-a),
                                    abs(math.dist(link['joint'],link['end'])-b)),f,eps)
            add('solve_gap',math.dist(link['end'],link['target']),f,data['solver_tolerance'])
            add('tip_error',math.dist(link['target'],link['actual']),f,eps)
            heads[k].append(link['actual'])
        for key in ['driver_error','support','floor']:
            add(key,row[key],f,eps)
        add('motion',row['motion'],f)
        need(vec(row['linear']) and number(row['head']) and number(row['chest']),'control channels missing')
    if peak['motion']['value']<=eps:flag('static',1)
    for k in heads:
        add('endpoints',math.dist(heads[k][0],heads[k][-1]),len(frames),eps)
    add('return',frames[-1]['motion'],len(frames),eps)
    for f in data['knots']:
        add('same_keys',math.dist(heads['hand.L'][f-1],frames[f-1]['linear']),f,eps)
    compare={k:acceleration(points,hz) for k,points in
             [('linear',[row['linear'] for row in frames]),('curve',heads['hand.L'])]}
    return dict(status='needs_correction' if issues else 'needs_visual_review',frames=len(frames),fps=hz,
                seconds=(len(frames)-1)/hz,chains=len(heads),knots=len(data['knots']),channels=data['channels'],
                acceleration=compare,maxima=peak,issues=issues,signoff=None)
