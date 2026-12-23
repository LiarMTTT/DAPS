"""Revision-bound selection evidence. No bpy import and no edit authority."""
from hashlib import sha256
import json
import math
from uuid import uuid4

from .dispatch import Pause, require, finite
from . import seams


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                             separators=(',', ':')).encode()).hexdigest()


def ids(items, size, name):
    require(isinstance(items, (list, tuple)) and all(type(i) is int and 0 <= i < size for i in items)
            and len(set(items)) == len(items), 'invalid ' + name)
    return sorted(items)


def stamp(scope, locked):
    return digest([sorted(scope), sorted(locked)])


# Runtime identity is stricter than a portable mesh token. Never resume a lease from disk.
IDENTITY = ('instance', 'document', 'scene', 'object', 'mesh', 'generation', 'intent',
            'token', 'selection', 'visibility', 'protection', 'uv')


def fresh(bound, current):
    require(current.get('connected') is True and current.get('busy') is False, 'disconnected or busy')
    for key in IDENTITY:
        require(bound.get(key) not in ('', None) and bound[key] == current.get(key),
                'stale selection: ' + key)


def capture_key(capture):
    return digest({k: capture[k] for k in ('size', 'coordinate_space', 'perspective_matrix', 'token')})


def independent(a, b):
    # Both directions point into the scene. A zoom, pan or roll alone is not a second angle.
    va, vb = a['forward'], b['forward']
    require(all(finite(v, 3) and abs(math.hypot(*v)-1) < 1e-5 for v in (va, vb)),
            'invalid view direction')
    return abs(sum(x*y for x, y in zip(va, vb))) < math.cos(math.radians(5))


def review(report, current=None):
    """Validate the evidence envelope for display. Re-raycast in Blender before selection."""
    require(report.get('schema') == 'daps.selection.1', 'unknown selection report')
    raw = {k: v for k, v in report.items() if k != 'digest'}
    require(digest(raw) == report['digest'], 'changed selection evidence')
    require(report['cut_authorized'] is False and report['signoff'] is None, 'unexpected authority')
    scope, locks, bound = report['scope'], report['locked'], report['binding']
    fresh(bound,bound)
    require(report['session'] and scope and all(
        type(i) is int and i>=0 for i in [*scope,*locks]) and
        all(sorted(set(s))==s for s in (scope,locks)), 'invalid selection scope')
    require(bound['protection'] == stamp(scope, locks), 'scope changed')
    require(1 <= len(report['stroke']) == len(report['samples']) <= 256 and
            type(report['radius']) in (int,float) and .25 <= report['radius'] <= 64,
            'invalid sample count or radius')
    require(report['state'] in ('reselect', 'needs_second_view', 'needs_visual_review'), 'unknown state')
    if current is not None:
        fresh(bound, current)
    views = report['views']
    require(1 <= len(views) <= 2, 'missing capture')
    for view in views:
        require(view['token'] == bound['token'] and view['capture_id'] == capture_key(view)
                and view['coordinate_space']=='normalized_top_left' and len(view['size'])==2
                and all(type(n) is int and 0<n<=65536 for n in view['size'])
                and len(view['perspective_matrix'])==4 and all(finite(row,4) for row in view['perspective_matrix']),
                'changed view or mesh')
    chain = report['chain']
    if report['state'] == 'reselect':
        require(report['issues'] and chain is None, 'unsafe selection')
    else:
        require(not report['issues'] and chain and chain['kind'] == 'open' and
                set(scope).isdisjoint(locks), 'incomplete path')
        require((len(views) == 1 and report['state'] == 'needs_second_view') or
                (len(views) == 2 and independent(*views) and report['state'] == 'needs_visual_review'),
                'missing oblique evidence')
        pairs = {}
        for edge in report['edges']:
            e = edge['id']
            require(e not in pairs and len(set(edge['faces'])) == 2 and set(edge['faces']) <= set(scope)
                    and set(edge['faces']).isdisjoint(locks), 'invalid shared edge or lock')
            pairs[e] = edge['vertices']
            require(len(edge['checks']) == len(views), 'incomplete edge checks')
            for view, check in zip(views, edge['checks']):
                require(check['capture_id'] == view['capture_id'] and check['clear'] is True and
                        check['probes'] >= 3 and 0 <= check['max_px'] <= .25, 'edge not verified')
        require(chain == seams.order(pairs, chain['vertices'][0]), 'changed chain direction')
        require([e['id'] for e in report['edges']] == chain['edges'], 'unordered evidence')
        require(len(report['stroke']) == len(report['samples']) >= 2 and
                [s['edge'] for s in report['samples']] == chain['edges'], 'lost or repeated sample')
        for coord, sample in zip(report['stroke'], report['samples']):
            first=sample['layers'][0]
            require(finite(coord, 2) and all(0 <= n <= 1 for n in coord) and
                    finite(sample['xy'], 2) and sample['layers'] and
                    math.dist(sample['xy'], [x*n for x,n in zip(coord, views[0]['size'])]) < 1e-5 and
                    not sample.get('reason') and 'obstructed_by' not in first and
                    first['faces'] and set(first['faces']) <= set(scope)-set(locks) and
                    sample['options'][0]['edge']==sample['edge'] and
                    0<=sample['options'][0]['distance_px']<=report['radius'] and
                    first['facing'] and min(first['facing'])>.025 and
                    len(sample['projection']) == len(views) and
                    all(p['clear'] is True and 0 <= p['error_px'] <= .25 for p in sample['projection']),
                    'incomplete point evidence')
    return dict(state=report['state'], issues=report['issues'], chain=chain, captures=len(views),
                scope_count=len(scope), lock_count=len(locks), revision=bound['token'],
                cut_authorized=False, execution='observation_only', signoff=None)


class Session:
    """One outstanding candidate. Pausing or observing drift consumes the whole plan."""

    def __init__(self):
        self.cancel('new')

    def cancel(self, reason):
        self.reason, self.key, self.bound, self.report = reason, None, None, None

    def begin(self, current):
        self.cancel('replaced')
        fresh(current, current)
        self.key, self.bound = uuid4().hex, dict(current)
        self.reason = 'capturing'
        return self.key

    def check(self, key, current):
        require(key and self.key == key, 'inactive or replaced selection')
        try:
            fresh(self.bound, current)
        except Pause:
            self.cancel('changed')
            raise

    def show(self, key, current, report):
        self.check(key, current)
        require(report['binding'] == self.bound and report['session'] == key, 'different request')
        review(report, current)
        self.report = report
        self.reason = report['state']

    def take(self, key, current, capture_id):
        self.check(key, current)
        report = self.report
        require(report and report['state'] == 'needs_visual_review', 'no reviewed pair of views')
        require(report['views'][-1]['capture_id'] == capture_id, 'view changed; verify this view again')
        review(report, current)
        self.cancel('consumed')
        return list(report['chain']['edges'])
