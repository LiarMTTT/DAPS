"""Portable checks for offline Blender rig reports. Only declared deform influences count."""
import hashlib
import json
import math
from pathlib import Path


def need(condition, message):
    if not condition:
        raise ValueError(message)


def num(x):
    return type(x) in (float, int) and math.isfinite(x)


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def checksum(item):
    encoded = json.dumps(item, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode('utf8')).hexdigest()


def check_digest(s):
    return isinstance(s, str) and len(s) == 64 and all(c in '0123456789abcdef' for c in s)


def validate_bones(spec):
    """An ordered tree with explicit bind positions, groups and sides. No coordinate guessing."""
    need(isinstance(spec, list) and len(spec) > 1, 'provide an ordered bone tree')
    seen = set()
    for i, b in enumerate(spec):
        name, parent = b['name'], b['parent']
        need(isinstance(name, str) and name.strip() == name and 0 < len(name.encode()) <= 55
             and '\0' not in name and name not in seen, 'invalid or duplicate bone name')
        need((parent is None if i == 0 else parent in seen), 'expected a single root and parent-first order')
        need(b['role'] in ('origin', 'deform') and (i == 0 or b['role'] == 'deform'), 'bad bone role')
        need(isinstance(b['group'], str) and b['group'].strip() and '\0' not in b['group']
             and len(b['group'].encode()) <= 63, 'bone collection required')
        need(b.get('widget','ring') in ('ring','ball','diamond'), 'unknown control shape')
        if 'radius' in b:
            need(num(b['radius']) and b['radius']>0, 'invalid control size')
        need(type(b['side']) is int and b['side'] in (-1, 0, 1), 'use explicit side codes')
        for key in ['head', 'tail']:
            need(len(b[key]) == 3 and all(num(c) for c in b[key]), 'bad bone coordinate')
        need(math.dist(b['head'], b['tail']) > 1.e-6, 'zero length bone')
        if 'axis' in b:
            z = b['axis']
            need(len(z) == 3 and all(num(c) for c in z), 'invalid roll reference')
            axis = [b['tail'][k] - b['head'][k] for k in range(3)]
            norm = math.hypot(*axis) * math.hypot(*z)
            need(norm > 0 and abs(sum(x*y for x, y in zip(axis, z))) < norm*.9999, 'ambiguous roll reference')
        seen.add(name)
    return seen


def validate_weights(spec, weights, vertices, maximum=4, eps=1e-5):
    names = validate_bones(spec)
    allowed = {b['name'] for b in spec if b['role'] == 'deform'}
    need(type(maximum) is int and maximum >= 1, 'invalid influence limit')
    need(len(weights) == vertices and vertices > 0, 'binding does not cover this mesh')
    used = set()
    for i, influences in enumerate(weights):
        need(isinstance(influences, dict) and 0 < len(influences) <= maximum, f'bad influence count at {i}')
        need(set(influences) <= allowed, f'unknown or nondeforming influence at {i}')
        need(all(num(v) and 0 < v <= 1 for v in influences.values()), f'invalid weight at {i}')
        need(abs(math.fsum(influences.values()) - 1) <= eps, f'unnormalized vertex {i}')
        used.update(influences)
    need(allowed == used, 'unused deform bones: ' + ', '.join(sorted(allowed-used)))
    return used


def profile_limits(profile):
    need(profile['schema'] == 'daps.rig.profile.1' and profile['signoff'] is None,
         'expected a working rig profile, no approval')
    for k in ('input_sha256','candidate_sha256'):
        need(check_digest(profile[k]), 'invalid file hash')
    need(profile['input_sha256'] != profile['candidate_sha256'], 'supply distinct source and candidate')
    validate_bones(profile['bones'])
    deform = {b['name'] for b in profile['bones'] if b['role']=='deform'}
    need(all(isinstance(profile[k], str) and profile[k].strip() for k in ('object','controller','armature')),
         'explicit objects required')
    need(len({profile['object'], profile['controller'], profile['armature']}) == 3, 'ambiguous object identity')
    first,last,n = (profile[k] for k in ('first','last','vertices'))
    need(all(type(x) is int for x in (first,last,n)) and first+2 <= last and n > 0, 'invalid range')
    need(num(profile['fps']) and profile['fps'] > 0 and num(profile['tolerance'])
         and 0 < profile['tolerance'] <= .001, 'invalid timebase or tolerance')
    need(type(profile['max_influences']) is int and profile['max_influences'] > 0,
         'invalid influence limit')
    zones = {}
    ids = set()
    for row in profile['regions']:
        key, vertices = row['name'], row['vertices']
        need(isinstance(key,str) and key and key not in zones and vertices, 'missing or duplicate region')
        need(all(type(v) is int and 0 <= v < n for v in vertices) and len(vertices)==len(set(vertices))
             and not ids.intersection(vertices), 'invalid region vertices')
        allowed = row['allow']
        need(isinstance(allowed,list) and allowed and len(set(allowed))==len(allowed)
             and set(allowed) <= deform, 'invalid influence whitelist')
        ids.update(vertices)
        zones[key] = row
    need(len(ids) == n, 'provide complete nonoverlapping vertex ownership')
    used = set()
    for hold in profile['holds']:
        a,b = hold['start'],hold['end']
        need(isinstance(hold['name'],str) and hold['name'] and hold['name'] not in used|{'motion','driver_error'}
             and type(a) is type(b) is int and first <= a <= b <= last,
             'invalid planted interval')
        used.add(hold['name'])
        need(hold.get('mode','fixed') in ('fixed','floor'), 'unknown hold mode')
        if hold.get('mode')=='floor':
            need(num(hold['z']), 'explicit world-space floor height required')
        sel = hold['vertices']
        need(sel and all(type(i) is int and 0 <= i < n for i in sel) and len(set(sel))==len(sel),
             'invalid planted vertices')
    return zones


def summarize(values, profile):
    zones = profile_limits(profile)
    need(values['schema']=='daps.rig.samples.1' and values['signoff'] is None, 'invalid rig evidence')
    need(values['profile_sha256']==checksum(profile), 'profile changed')
    need(check_digest(values['rest_mesh_sha256']) and values['rest_mesh_sha256']==values['candidate_mesh_sha256'],
         'rest geometry or UV mismatch')
    first,last,n = (profile[k] for k in ('first','last','vertices'))
    eps = profile['tolerance']
    expected = {b['name']:b for b in profile['bones']}
    deform = {k for k,b in expected.items() if b['role']=='deform'}
    issues = {}
    examples = {}
    def flag(reason, value):
        issues[reason] = issues.get(reason,0)+1
        if len(examples.setdefault(reason,[])) < 8:
            examples[reason].append(value)
    weights = values['weights']
    need(len(weights)==n, 'incomplete weight coverage')
    peak, drift, used = 0, 0., set()
    histogram = {}
    for row in zones.values():
        allowed = set(row['allow'])
        for i in row['vertices']:
            inf = weights[i]
            need(isinstance(inf,dict) and set(inf)<=deform and all(num(x) and 0 < x <= 1 for x in inf.values()),
                 'invalid influence sample')
            used.update(inf)
            total = len(inf)
            histogram[str(total)] = histogram.get(str(total),0)+1
            peak = max(peak,total)
            delta = abs(math.fsum(inf.values())-1)
            drift = max(drift,delta)
            if not total:
                flag('unbound',i)
            if delta>1e-5:
                flag('unnormalized',i)
            if total>profile['max_influences']:
                flag('over_limit',i)
            if set(inf)-allowed:
                flag('out_of_region',dict(vertex=i,region=row['name'],bones=sorted(set(inf)-allowed)))
    for name in sorted(deform-used):
        flag('unused_bone',name)
    need(set(values['probes'])==set(expected), 'missing joint probe')
    # Count the union of descendants with nonzero weights. One vertex may use several descendants.
    coverage = {name:set() for name in expected}
    for i, row in enumerate(weights):
        for name in row:
            coverage[name].add(i)
    for name in reversed(expected):
        parent=expected[name]['parent']
        if parent is not None:
            coverage[parent].update(coverage[name])
    for name,probe in values['probes'].items():
        need(all(type(probe[k]) is int and 0<=probe[k]<=n for k in ('affected','moved','unrelated')),
             'invalid joint probe')
        need(num(probe['peak']) and probe['peak']>=0, 'invalid probe displacement')
        if (len(coverage[name])!=probe['affected'] or probe['unrelated']>probe['moved'] or
            probe['moved']-probe['unrelated']>probe['affected'] or
            (probe['peak']>eps)!=bool(probe['moved'])):
            flag('probe_coverage',name)
        if not probe['moved']:
            flag('inactive_joint',name)
        if probe['unrelated']:
            flag('unexpected_motion',name)
    frames = values['frames']
    need(len(frames)==last-first+1, 'missing frames')
    maxima = {}
    for i,row in enumerate(frames):
        f = row['frame']
        need(type(f) is int and f==first+i, 'invalid frame order')
        active = {h['name'] for h in profile['holds'] if h['start']<=f<=h['end']}
        need(set(row['holds'])==active, 'missing planted interval evidence')
        for label,value in {**row['holds'],'motion':row['motion'],'driver_error':row['driver_error']}.items():
            need(num(value) and value>=0, 'invalid per-frame value')
            if label not in maxima or value > maxima[label]['value']:
                maxima[label] = dict(frame=f,value=value)
        if row['driver_error']>eps:
            flag('controller_mismatch',f)
        for key,drifted in row['holds'].items():
            if drifted>eps:
                item=next(v for v in profile['holds'] if v['name']==key)
                flag('floor_penetration' if item.get('mode')=='floor' else 'hold_drift',dict(name=key,frame=f))
    for index,key in [(0,'bind_drift'),(-1,'return_drift')]:
        if frames[index]['motion']>eps:
            flag(key,frames[index]['frame'])
    if maxima['motion']['value']<=eps:
        flag('static_clip',first)
    return dict(status='needs_correction' if issues else 'needs_visual_review',
                vertices=n, bones=len(expected), deform_bones=len(deform), regions=len(zones),
                influences=histogram, max_influences=peak, max_weight_error=drift,
                frames=len(frames), seconds=(last-first)/profile['fps'], maxima=maxima,
                return_delta=frames[-1]['motion'], issues=issues, examples=examples, signoff=None)
