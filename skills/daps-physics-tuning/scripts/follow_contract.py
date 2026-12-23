"""Recompute switch isolation, response, return to baseline and optional contact observations."""
import math


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def sha(x):
    return type(x) is str and len(x)==64 and all(t in "0123456789abcdef" for t in x)


def peak(values):
    v=max(values)
    return dict(value=v,frame=values.index(v)+1)


def summarize(data,plan):
    need(data['schema']=='daps.follow.samples.1' and plan['schema']=='daps.follow.profile.1'
         and plan['signoff'] is None and data['signoff'] is None,'expected unsigned layer observations')
    need(all(data[k]==plan[k] for k in ('input_sha256','candidate_sha256','object','controller',
         'armature','action','frames','fps','boundaries','tolerance','layers','contact_regions')),
         'different action, data or plan')
    need(sha(data['input_sha256']) and sha(data['candidate_sha256']) and data['input_sha256']!=data['candidate_sha256'],
         'invalid or identical generation')
    need(sha(data['rest']) and data['rest']==data['mesh'],'unexpected geometry change')
    eps=data['tolerance'];n=data['frames'];points=data['boundaries']
    need(type(n) is int and n>=3 and number(data['fps']) and data['fps']>0
         and number(eps) and 0<eps<=.001,'check duration, rate or tolerance')
    need(points and points[0]==1 and points[-1]==n and all(type(i) is int for i in points)
         and sorted(set(points))==points,'invalid reset frames')
    groups=data['layers']
    need(groups and set(data['observations'])==set(groups) and not set(groups)&{'body','full'},
         'missing isolated trials or invalid layer')
    ids=set()
    def trial(key,values,tol=None):
        entry=peak(values)
        if tol is not None and entry['value']>tol:
            issues[key]=dict(first=next(i for i,v in enumerate(values,1) if v>tol),peak=entry)
        return entry
    status={};issues={}
    for key,names in groups.items():
        need(key.isidentifier() and key.isascii() and isinstance(names,list) and names and
             all(isinstance(x,str) and x for x in names) and len(set(names))==len(names)
             and ids.isdisjoint(names),'invalid layer ownership')
        ids.update(names)
        rows=data['observations'][key]
        need(len(rows)==n,'incomplete isolated motion')
        disp=[];combined=[];other=[]
        for f,row in enumerate(rows,1):
            need(type(row['frame']) is int and row['frame']==f and len(row['delta'])==len(names)
                 and all(len(v)==3 and all(number(x) for x in v)for v in row['delta']),'bad bone samples')
            need(all(number(row[k]) and row[k]>=0 for k in ('combined','other')),'invalid layer errors')
            disp.append(max(math.hypot(*v) for v in row['delta']))
            other.append(row['other']);combined.append(row['combined'])
        need(all(number(v) for v in disp),'nonfinite displacement')
        if max(disp)<=eps:issues[key+'/static']=dict(first=1,peak=peak(disp))
        residual=[d if f in points else 0. for f,d in enumerate(disp,1)]
        status[key]=dict(peak=peak(disp),return_error=trial(key+'/return',residual,eps),
                         cross_talk=trial(key+'/cross_talk',other,eps),
                         mismatch=trial(key+'/mismatch',combined,eps))
    regions=data['contact_regions'];contacts={}
    need(isinstance(regions,list) and len(set(regions))==len(regions)
         and all(isinstance(k,str) and k and '/' not in k for k in regions),'bad contact mask')
    need(set(data['contacts'])==({'body','full',*groups} if regions else set()),'incomplete contact trials')
    for mode,rows in data['contacts'].items():
        need(len(rows)==n,'incomplete contact timeline')
        cases=set()
        for f,row in enumerate(rows,1):
            need(type(row['frame']) is int and row['frame']==f,'missing contact frame')
            for k,v in row['pairs'].items():
                pair=k.split('/')
                need(len(pair)==2 and pair==sorted(pair) and set(pair)<=set(regions)
                     and type(v) is int and v>0,'invalid contact count')
                cases.add(k)
        contacts[mode]={}
        for k in sorted(cases):
            values=[row['pairs'].get(k,0) for row in rows]
            contacts[mode][k]=dict(first=next(i for i,v in enumerate(values,1)if v),
                                   peak=peak(values),frames=sum(v>0 for v in values))
    return dict(status='needs_correction' if issues else 'needs_visual_review',signoff=None,frames=n,
                layers=status,issues=issues,contacts=contacts,contact_scope='candidates' if regions else 'not_measured')
