"""Symmetric orthographic head fitting, in local millimetres. No character data here."""
import hashlib
import math
import time

import numpy as np

from fit_math import need

METHODS = ("cage", "landmarks", "surface", "multiview")


def fingerprint(points, edges):
    h = hashlib.sha256()
    for arr, dtype in [(points, '<f4'), (edges, '<i4')]:
        a = np.ascontiguousarray(arr, dtype=dtype)
        h.update(np.asarray(a.shape, '<i4').tobytes())
        h.update(a.tobytes())
    return h.hexdigest()


def _float_array(a, shape):
    a = np.asarray(a, dtype=np.float64)
    need(a.shape == shape and np.isfinite(a).all(), 'wrong dimensions or nonfinite coordinates')
    return a


def _ramp(t):
    a = np.clip(t, 0., 1.)
    return a*a*(3.-2.*a)


def _window(points, support):
    lo, a, b, hi = support
    return np.prod(_ramp((points-lo)/(a-lo))*_ramp((hi-points)/(hi-b)), axis=1)


def _spline(t):
    t = np.abs(t)
    return np.where(t < 1., (4.+t*t*(3.*t-6.))/6., np.maximum(2.-t, 0.)**3/6.)


def _basis(p, centers, widths, cage, support):
    """Symmetric vector field. X is odd at the sagittal plane, Y and Z are even."""
    x, y, z = [v[:, None] for v in p.T]
    a, b, c = centers.T
    sx, sy, sz = widths.T
    if cage:
        f = _spline((y-b)/sy)*_spline((z-c)/sz)
        left, right = _spline((x-a)/sx), _spline((x+a)/sx)
    else:
        f = np.exp(-.5*(((y-b)/sy)**2 + ((z-c)/sz)**2))
        left, right = np.exp(-.5*((x-a)/sx)**2), np.exp(-.5*((x+a)/sx)**2)
    f *= _window(p, support)[:, None]
    f[:, a == 0.] *= .5
    return f*(left-right), f*(left+right)


def _projectors(plan, size, support):
    cams = {}
    for name, item in plan['cameras'].items():
        a = _float_array(item['axes'], (2, 3))
        need(np.allclose(a @ a.T, np.eye(2), atol=1.e-6), 'non-orthonormal camera')
        scale = float(item['pixels_per_mm'])
        need(0. < scale < 1.e5, 'invalid camera scale')
        cams[name] = a, _float_array(item['origin_px'], (2,)), scale
    rows = []
    for item in plan['measurements']:
        i = item['vertex']
        need(type(i) is int and 0 <= i < size, 'landmark index')
        name = item['camera']
        a, o, scale = cams[name]
        need(len(item['xy_px']) == 2, 'a point must have two coordinates')
        for j, v in enumerate(item['xy_px']):
            if v is None:
                continue
            w = float(item['weight'])
            role = item['role']
            need(role in ('base', 'joint', 'check') and 0. < w < 1.e4 and math.isfinite(v), 'observation')
            rows.append((i, a[j], (v-o[j])/scale, w, role, name, item['label'], j, scale))
    need(sum(row[4] == 'base' for row in rows) >= 6, 'insufficient constraints')
    need(any(r[4] == 'joint' for r in rows), 'no joint-view measurements')
    need(any(r[4] == 'check' for r in rows), 'reserve independent evidence')
    need(len({r[5] for r in rows if r[4] != 'check'}) >= 2, 'multiple views required')
    return rows


def prepare(points, edges, plan):
    """Validate a topology-specific plan. Coordinates supplied in metres, calculations in mm."""
    need(plan.get('schema') == 'daps.identity.1', 'identity schema')
    from fit_scope import require_target
    require_target('base-identity',plan.get('fit_target'))
    need(len(points) > 0 and 0 < len(edges) and np.asarray(edges).shape == (len(edges), 2)
         and np.issubdtype(np.asarray(edges).dtype, np.integer), 'invalid mesh')
    need(np.min(edges) >= 0 and np.max(edges) < len(points), 'edge outside mesh')
    need(plan['basis_sha256'] == fingerprint(points, edges), 'basis coordinates or ordered edges changed')
    origin = _float_array(plan['origin_mm'], (3,))
    p = _float_array(points, (len(points), 3))*1000. - origin
    support = _float_array(plan['support_mm'], (4, 3))
    need((np.diff(support, axis=0) > 0.).all() and np.allclose(support[:, 0], -support[::-1, 0]),
         'check support and symmetry')
    locked = np.asarray(plan['locked'])
    need(locked.ndim == 1 and locked.dtype.kind in 'iu' and len(locked)
         and locked.min() >= 0 and locked.max() < len(p), 'locked indices')
    need(np.all(_window(p[locked], support) == 0.), 'falloff overlaps a locked point')
    rows = _projectors(plan, len(p), support)
    return p, np.asarray(edges), support, rows, plan


def _centers(p, rows, plan, cage):
    if cage:
        step = _float_array(plan['cage_pitch_mm'], (3,))
        dims = plan['cage_shape']
        need(len(dims) == 3 and all(type(i) is int and 2 <= i <= 32 for i in dims)
             and np.prod(dims) <= 800 and (step > 0.).all(), 'cage dimensions')
        c = np.indices(dims).reshape(3, -1).T*step + _float_array(plan['cage_origin_mm'], (3,))
        need(c[:, 0].min() == 0., 'cage must begin at symmetry plane')
        return c, np.broadcast_to(step, c.shape)
    # One kernel per distinct primary control. Extra views never generate knots.
    ids = sorted({i for i, _, _, _, role, *_ in rows if role == 'base'})
    need(len(ids) <= 512, 'reduce landmarks to sparse controls')
    c = p[ids].copy()
    c[:, 0] = np.abs(c[:, 0])
    c = np.unique(c.round(4), axis=0)
    widths = _float_array(plan['smooth_mm'], (3,))
    need((widths > 0.).all(), 'positive kernel widths required')
    return c, np.broadcast_to(widths, c.shape)


def _penalty(p, edges, centers, widths, support):
    # Retain local edge vectors and the differential coordinates of each surface.
    # This uses every connected patch, including separate eyelids, lips and inserts.
    a, b = edges.T
    lengths = np.linalg.norm(p[a]-p[b], axis=1)
    usable = lengths > .00001
    a, b = a[usable], b[usable]
    deg = np.maximum(np.bincount(np.r_[a,b], minlength=len(p)), 1.)[:, None]
    result = []
    for f in _basis(p, centers, widths, False, support):
        delta = f[a]-f[b]
        lap = np.zeros_like(f)
        np.add.at(lap, a, delta)
        np.add.at(lap, b, -delta)
        lap /= deg
        result.append(.006*(delta.T@delta) + .21*(lap.T@lap))
    return result

class Field:
    def __init__(self, centers, widths, support, cage, factors):
        self.centers, self.widths, self.support = centers, widths, support
        self.cage, self.factors = cage, factors

    def __call__(self, pts):
        """Displacement in mm, e.g. for all controls of an editable Blender lattice."""
        pts = _float_array(pts, (len(pts), 3))
        out = np.zeros_like(pts)
        ids = np.flatnonzero(_window(pts, self.support))
        for start in range(0, len(ids), 2048):
            key = ids[start:start+2048]
            x, yz = _basis(pts[key], self.centers, self.widths, self.cage, self.support)
            out[key, 0] = x@self.factors[0]
            out[key, 1:] = yz@self.factors[1:].T
        return out


def solve(prepared, method):
    t0 = time.perf_counter()
    p, edges, support, rows, plan = prepared
    need(method in METHODS, 'unknown identity method')
    cage = method == 'cage'
    joint = method == 'multiview'
    centers, widths = _centers(p, rows, plan, cage)
    n = len(centers)
    fit = [r for r in rows if r[4] == 'base' or (joint and r[4] == 'joint')]
    anchors = p[[r[0] for r in fit]]
    axis = np.stack([r[1] for r in fit])
    x, yz = _basis(anchors, centers, widths, cage, support)
    A = np.hstack([axis[:, j:j+1]*v for j, v in enumerate((x, yz, yz))])
    need(np.linalg.matrix_rank(axis) == 3, 'measurements do not constrain all spatial axes')
    d = np.array([r[2] for r in fit]) - np.sum(anchors*axis, axis=1)
    weight = np.array([r[3] for r in fit])
    reg = np.eye(n*3)*(.009 if cage else .014 if method == 'landmarks' else .0028)
    if method in ('surface', 'multiview'):
        xx, yy = _penalty(p, edges, centers, widths, support)
        for i, op in enumerate((xx, yy, yy)):
            sl = slice(i*n, (i+1)*n)
            reg[sl, sl] += op
    robust = np.ones(len(fit))
    for _ in range(4 if joint else 1):
        left = A.T*(weight*robust)
        co = np.linalg.solve(left@A+reg, left@d)
        # Huber IRLS reduces the impact of inconsistent stylized projections.
        robust = np.minimum(1., 2.5/np.maximum(np.abs(A@co-d), 1.e-10))
    need(np.isfinite(co).all(), 'nonfinite solution')
    field = Field(centers, widths, support, cage, co.reshape(3, -1))
    return field, dict(solve_ms=round(1000.*(time.perf_counter()-t0),3),
                       train_coordinates=len(fit), centers=n)


def residuals(prepared, positions_mm):
    """Report independent observations in their own camera as well as training residuals."""
    p, edges, support, rows, plan = prepared
    q = _float_array(positions_mm, p.shape)
    delta = np.linalg.norm(q-p, axis=1)
    a, b = edges.T
    rest = np.linalg.norm(p[a]-p[b], axis=1)
    valid = rest > .01
    stretch = np.linalg.norm(q[a]-q[b], axis=1)[valid]/rest[valid]
    stats = {}
    for role in ('base', 'joint', 'check'):
        selected = [r for r in rows if r[4] == role]
        err = np.asarray([(q[i]@axis - target)*scale for i,axis,target,*_,scale in selected])
        stats[role] = {'n':len(err),'rms_px':float(np.sqrt(np.mean(err*err))),
                       'peak_px':float(abs(err).max())}
    return dict(observations=stats, moved=int(sum(delta>.01)), peak_mm=float(delta.max()),
                lock_mm=float(delta[plan['locked']].max()),
                rms_mm=float(np.sqrt(np.mean(delta*delta))),
                edge_ratio_p01_p99=np.percentile(stretch, [1,99]).tolist(),
                edge_min=float(stretch.min()),edge_max=float(stretch.max()))

def sample_grid(field, size, step, center, locked_mm=None):
    """Sample a spline cage and reject orientation reversals, including interpolated cells."""
    size = np.asarray(size)
    need(size.shape == (3,) and size.dtype.kind in "iu" and np.all((size>=4)&(size<=64))
         and np.prod(size) <= 32000, 'grid dimensions')
    step, center = _float_array(step,(3,)), _float_array(center,(3,))
    need(np.min(step)>0., 'grid step')
    idx = np.indices(tuple(size[::-1])).reshape(3,-1)[::-1].T
    q = (idx-.5*(size-1))*step+center
    offset = _float_array(field(q), q.shape)
    # Cubic interpolation reaches two cells beyond a knot. A zero displacement at
    # the exact lock point alone does not protect it after resampling.
    protected = np.zeros(len(q), dtype=bool)
    if locked_mm is not None:
        locks = _float_array(locked_mm,(len(locked_mm),3))
        for point in locks:
            protected |= (np.abs(q-point) < 2.*step + .001).all(axis=1)
        offset[protected] = 0.
    grid = (offset+q).reshape((*size[::-1],3))
    # Check the control grid, then the derivative of its uniform cubic B-spline at
    # knots and half-knots. This is a sampled bound, not an injectivity proof.
    diff = np.stack(np.gradient(grid, *step[::-1], axis=(0,1,2))[::-1], axis=-1)
    raw = np.linalg.det(diff)
    need(raw.min() > 0., 'control grid reverses orientation')

    def blend(a, axis, kernel):
        return sum(v*np.take(a,range(i,i+a.shape[axis]-3),axis=axis) for i,v in enumerate(kernel) if v)

    minima = [float(raw.min())]
    maxima = [float(raw.max())]
    for phase in (0., .5):
        t = phase
        w = [(1-t)**3/6., (4-6*t*t+3*t**3)/6., (1+3*t+3*t*t-3*t**3)/6., t**3/6.]
        dw = [-.5*(1-t)**2, -2*t+1.5*t*t, .5+t-1.5*t*t, .5*t*t]
        axes = []
        for axis in range(3):
            a = grid
            for j in range(3):
                a = blend(a, j, dw if j == 2-axis else w)
            axes.append(a/step[axis])
        det = np.linalg.det(np.stack(axes,axis=-1))
        minima.append(float(det.min()))
        maxima.append(float(det.max()))
    need(min(minima) > 0., 'spline reverses orientation')
    return offset, dict(min_det=min(minima), max_det=max(maxima),
                        protected_controls=int(protected.sum()), samples=int(len(q)+2*np.prod(size-3)))

def compare(points, edges, plan, grid):
    """Four solutions on one input. Returns sampled control fields and pre-Blender metrics."""
    prep = prepare(points, edges, plan)
    p = prep[0]
    size, step, center = (np.asarray(grid[k]) for k in ('size','step_mm','center_mm'))
    arrays = dict(source=points, size=size, step=step, center=center)
    results = {'source': residuals(prep,p)}
    for method in METHODS:
        t0 = time.perf_counter()
        field, stats = solve(prep,method)
        q = p+field(p)
        row = residuals(prep,q)
        arrays[method] = (q+plan['origin_mm'])*.001
        arrays['grid_'+method], quality = sample_grid(field,size,step,center,p[plan['locked']])
        row.update(stats, **quality, total_ms=round(1000.*(time.perf_counter()-t0),3))
        results[method]=row
    return arrays, results


def main():
    import argparse
    import json
    from pathlib import Path
    from fit_contract import read
    parser=argparse.ArgumentParser(description='Compare four head fits. Creates a new local output directory.')
    for k in ('mesh','plan','grid','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    from fit_scope import UniqueTargetAction
    parser.add_argument('--fit-target',choices=('head','body'),required=True,
                        action=UniqueTargetAction)
    args=parser.parse_args()
    plan=read(args.plan)
    need(args.fit_target=='head' and plan.get('fit_target')==args.fit_target,
         'head solve needs explicit matching fit_target=head')
    with np.load(args.mesh,allow_pickle=False) as data:
        arrays,stats=compare(data['p'],data['edges'],plan,read(args.grid))
    folder=args.out.absolute()
    need(folder==folder.resolve() and folder.parent.is_dir(), 'use an existing parent without symlinks')
    folder.mkdir(exist_ok=False)
    np.savez_compressed(folder/'solve.npz',**arrays)
    (folder/'solve.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print('Computed four fields. Reopen and inspect an independent candidate before handback.')


if __name__=='__main__':
    main()
