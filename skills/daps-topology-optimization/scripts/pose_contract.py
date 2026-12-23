"""Recompute a local two-triangle comparison from the per-frame observations. No bpy."""
import math


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sane(value):
    return type(value) in (int,float) and math.isfinite(value)


def summarize(data):
    need(data['schema']=='daps.pose.samples.1' and data['signoff'] is None,'wrong samples or unexpected signoff')
    first,last,fps,limit=(data[k] for k in ('first','last','fps','watch_degrees'))
    need(type(first) is int and type(last) is int and last-first>=2 and
         sane(fps) and fps>0 and sane(limit) and 0<limit<180,'invalid timeline or angle')
    for name in ('input_sha256','candidate_sha256','protected_sha256'):
        digest=data[name]
        need(isinstance(digest,str) and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),
             'invalid binding digest')
    need(isinstance(data['object'],str) and data['object'] and data['input_sha256']!=data['candidate_sha256'],
         'two different inputs required')
    need(data['mapping'] and type(data['vertices']) is int and data['vertices']>=4 and
         (last-first+1)*data['vertices']<=20000000,'missing or invalid binding')
    need(set(data['reset'])=={'before','after'},'invalid return samples')
    need(all(sane(data[k]) and data[k]>=0 for k in ('position_tolerance','max_point_delta')),
         'invalid motion delta')
    need(data['max_point_delta']<=data['position_tolerance']<=.001,'vertex positions diverged')
    need(len(data['frames'])==last-first+1 and
         all(type(row['frame']) is int and row['frame']==first+i for i,row in enumerate(data['frames'])),
         'incomplete frame sequence')
    patches=[item['parent'] for item in data['mapping']]
    need(len(patches)==len(set(patches)) and all(type(p) is int and p>=0 for p in patches),'invalid parent faces')
    for item in data['mapping']:
        a,b=item['before'],item['after']
        need(len(a)==len(b)==2 and len(set(a+b))==4 and
             all(type(v) is int and 0<=v<data['vertices'] for v in a+b),'invalid diagonals')
    for row in data['frames']:
        need(sane(row['max_point_delta']) and 0<=row['max_point_delta']<=data['position_tolerance'],
             'invalid per-frame drift')
        for key in ('before','after'):
            need([m['parent'] for m in row[key]]==patches,'missing local measurement')
            for sample in row[key]:
                need(sane(sample['fold']) and 0<=sample['fold']<=180 and
                     sane(sample['min_stretch']) and sane(sample['max_stretch']) and
                     0<sample['min_stretch']<=sample['max_stretch'],'invalid deformation measurement')
    need(data['max_point_delta']==max(r['max_point_delta'] for r in data['frames']),'changed point comparison')
    result={}
    for key in ('before','after'):
        samples=[(row['frame'],s) for row in data['frames'] for s in row[key]]
        worst=max(samples,key=lambda item:item[1]['fold'])
        def strain(item):
            return max(item[1]['max_stretch'],1/item[1]['min_stretch'])
        peak=max(samples,key=strain)
        reset=data['reset'][key]
        need(sane(reset) and reset>=0,'invalid return sample')
        result[key]=dict(peak_fold=worst[1]['fold'],fold_frame=worst[0],fold_parent=worst[1]['parent'],
                         first_watch=next((f for f,s in samples if s['fold']>=limit),None),
                         peak_stretch_factor=strain(peak),stretch_frame=peak[0],stretch_parent=peak[1]['parent'],
                         return_delta=reset)
    status='needs_visual_review' if max(data['reset'].values())<=data['position_tolerance'] else 'return_drift'
    return dict(status=status,frames=last-first+1,duration_seconds=(last-first)/fps,
                watch_degrees=limit,patches=patches,**result)
