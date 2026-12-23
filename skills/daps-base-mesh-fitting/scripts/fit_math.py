"""Numerical geometry in metres. +X is the character's left, -Y the front."""
from collections import Counter, defaultdict
import hashlib
import numpy as np

SIDES = ('L', 'R')
LIMBS = ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'toe')
LANDMARKS = ('pelvis', 'spine', 'chest', 'neck', 'head') + tuple(
    part + '.' + s for s in SIDES for part in LIMBS)
Z_JOINTS = ('ankle', 'knee', 'hip', 'shoulder')
X_JOINTS = ('shoulder', 'elbow', 'wrist')
CAGE_LEVELS = ('lower', 'seat', 'waist', 'ribs', 'upper')
TARGETS = tuple(k + '_z' for k in Z_JOINTS) + tuple(k + '_x' for k in X_JOINTS)
TARGETS += ('hip_x',)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def scalar(x, lo, hi, name):
    need(type(x) in (float, int) and lo <= x <= hi and np.isfinite(x), 'invalid '+name)
    return float(x)


def digest(*arrays):
    h = hashlib.sha256()
    for a in arrays:
        a = np.ascontiguousarray(a)
        h.update(str((a.dtype.str, a.shape)).encode('ascii'))
        h.update(a.tobytes())
    return h.hexdigest()


def smooth(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3-2*t)


def cubic(x, knots, values):
    """Monotone cubic Hermite segments. Extrapolate linearly, never overshoot a segment."""
    k, v = np.asarray(knots, float), np.asarray(values, float)
    need(k.ndim == 1 and k.shape == v.shape and len(k) >= 2, 'bad knots')
    d = np.diff(k)
    need(np.all(d > 1e-8) and np.isfinite(v).all(), 'knots out of order')
    f = np.diff(v)/d
    m = np.zeros_like(v)
    m[0], m[-1] = f[0], f[-1]
    ok = f[1:]*f[:-1] > 0
    w, z = 2*d[1:]+d[:-1], d[1:]+2*d[:-1]
    m[1:-1][ok] = (w[ok]+z[ok])/(w[ok]/f[:-1][ok]+z[ok]/f[1:][ok])
    i = np.clip(np.searchsorted(k, x)-1, 0, len(k)-2)
    t = (x-k[i])/d[i]
    y = v[i]+(v[i+1]-v[i])*t*t*(3-2*t)+d[i]*t*(1-t)*((1-t)*m[i]-t*m[i+1])
    return np.where(x < k[0], v[0]+(x-k[0])*m[0],
                    np.where(x > k[-1], v[-1]+(x-k[-1])*m[-1], y))


def directed_boundary(points, faces, seed=None):
    """Find a unique neck border, not a collection of unconnected high vertices."""
    occur = Counter(tuple(sorted((int(a), int(b)))) for f in faces
                    for a, b in zip(f, (*f[1:], f[0])))
    links = defaultdict(set)
    for (a, b), n in occur.items():
        need(a != b and n <= 2, 'degenerate or non-manifold edge')
        if n == 1:
            links[a].add(b)
            links[b].add(a)
    remaining = set(links)
    options = []
    floor = points[:, 2].min()
    while remaining:
        start = min(remaining)
        loop = [start]
        while True:
            a = loop[-1]
            need(len(links[a]) == 2 and a in remaining, 'branched open edge')
            remaining.remove(a)
            b = min(links[a] - set(loop[-2:-1]))
            if b == start:
                break
            loop.append(b)
        p = points[loop]
        if (p[:, 0].min() < 0 < p[:, 0].max()
                and p[:, 2].min() > floor + .86*np.ptp(points[:, 2])
                and (seed is None or seed in loop)):
            options.append(loop)
    need(len(options) == 1, 'expected one upper neck opening straddling the centre line')
    loop = options[0]
    p = points[loop]
    start = int(np.argmin(p[:, 1]+np.abs(p[:, 0])*.15)) if seed is None else loop.index(seed)
    loop = loop[start:]+loop[:start]
    if points[loop[1], 0] < points[loop[-1], 0]:
        loop = loop[:1]+loop[:0:-1]
    need(len(loop) >= 8, 'neck needs at least eight samples')
    return loop


def check_curve(ids, faces, closed=False):
    edges = {tuple(sorted((a, b))) for f in faces for a, b in zip(f, (*f[1:], f[0]))}
    need(len(ids) >= 2 and len(ids) == len(set(ids)), 'repeated landmark')
    need(all(tuple(sorted(pair)) in edges for pair in zip(
        ids, list(ids[1:])+(list(ids[:1]) if closed else []))), 'landmarks are not consecutive mesh edges')


class Fit:
    """A global size, independent symmetric joint spans and an independent head allocation."""
    def __init__(self, points, neck, anchors, spec):
        need(set(LANDMARKS) <= set(anchors), 'incomplete joints')
        need(all(np.isfinite(a).all() and np.shape(a) == (3,) for a in anchors.values()), 'bad anchor')
        self.height = scalar(spec['height_cm'], 40, 300, 'height')/100
        self.head = self.height/scalar(spec['heads'], 4, 11, 'heads')
        self.floor = float(points[:, 2].min())
        join = points[neck, 2].mean()-self.floor
        self.scale = (self.height-.90*self.head)/join
        q = spec.get('targets_cm', {})
        need(isinstance(q, dict) and not q.keys()-set(TARGETS), 'unknown joint target')
        def pair(key, axis):
            a, b = (anchors[key+'.'+side] for side in SIDES)
            need(a[0] > 0 > b[0], 'inverted L/R: '+key)
            if axis == 0:
                return (a[0]-b[0])/2
            return (a[axis]+b[axis])/2
        self.zk = np.array([0]+[pair(k, 2)-self.floor for k in Z_JOINTS]+[join])
        self.xk = np.array([0]+[pair(k, 0) for k in X_JOINTS])
        self.zv, self.xv = self.zk*self.scale, self.xk*self.scale
        self.hip = pair('hip', 0)
        self.hip_ratio = 1.
        for key, val in q.items():
            v = scalar(val, 0.01, spec['height_cm']*1.5, key)/100
            if key.endswith('_z'):
                self.zv[1+Z_JOINTS.index(key[:-2])] = v
            elif key == 'hip_x':
                self.hip_ratio = v/(self.hip*self.scale)
            else:
                self.xv[1+X_JOINTS.index(key[:-2])] = v
        for ks, vs in ((self.zk, self.zv), (self.xk, self.xv)):
            need(np.all(np.diff(ks)>1e-5), 'wrong rest pose or non-monotonic source joints')
            ratios = np.diff(vs)/np.diff(ks)/self.scale
            need(np.all((ratios >= .53) & (ratios <= 1.60)), 'joint order or span out of range')
        need(.75 < self.hip_ratio < 1.25, 'hip shift too large')
        self.anchors = {k: self.map(np.array(v, float)) for k, v in anchors.items()}
        self.cage = spec.get('cage', {})
        need(isinstance(self.cage, dict) and not self.cage.keys()-set(CAGE_LEVELS), 'unknown cage level')
        for k, pair_value in self.cage.items():
            need(isinstance(pair_value, list) and len(pair_value)==2, 'expected width and depth')
            for v in pair_value:
                scalar(v, .80, 1.22, k)
        for k, v in q.items():
            need(abs(self.values()[k]-v)<.02, 'target missed: '+k)

    def values(self):
        def get(k, axis):
            l, r = (self.anchors[k+'.'+s][axis] for s in SIDES)
            return float(50*(l-r if axis==0 else l+r))
        return {k: get(k[:-2], 0 if k[-1]=='x' else 2) for k in TARGETS}

    def map(self, p):
        p = np.asarray(p, float)
        x, y, z = p[..., 0], p[..., 1], p[..., 2]-self.floor
        h = cubic(z, self.zk, self.zv)
        # At and above the neck, translate the socket rigidly with the last anchor.
        h = np.where(z >= self.zk[-1], self.zv[-1]+(z-self.zk[-1])*self.scale, h)
        band = smooth((z-self.zk[3])/(self.zk[4]-self.zk[3]) * 1.32)
        band *= 1-smooth((z-self.zk[4])/(self.zk[-1]-self.zk[4]))
        upper = cubic(np.abs(x), self.xk, self.xv)
        upper = np.where(np.abs(x)>self.xk[-1], self.xv[-1]+(np.abs(x)-self.xk[-1])*self.scale, upper)
        lateral = (upper*np.sign(x)-x*self.scale)*band
        lower = smooth((z-self.zk[2])/(self.zk[3]-self.zk[2]))*(1-band)
        extra = (self.hip_ratio-1)*self.scale*np.clip(x, -self.hip, self.hip)*lower
        return np.stack((x*self.scale+lateral+extra, y*self.scale, h), -1)

    def cage_spec(self, p):
        """A 3×3×7 linear lattice restricted to the torso. Pins outside are exact."""
        c = self.values()
        hip, shoulder = c['hip_z']/100, c['shoulder_z']/100
        span = shoulder-hip
        lo, hi = hip-.48*span, shoulder-.03*span
        z = np.linspace(lo, hi, 7)
        dims = np.array([self.height*.34, self.height*.34, hi-lo])
        center = np.array([0., 0., (hi+lo)/2])
        w = smooth((p[:, 2]-lo)/(.18*span))*smooth((hi-p[:, 2])/(.13*span))
        w *= 1-smooth((np.abs(p[:, 0])-.122*self.height)/(.04*self.height))
        factors = np.array([[1, 1]]+[self.cage.get(k, [1, 1]) for k in CAGE_LEVELS]+[[1, 1]],float)
        predicted = p.copy()
        for j in range(2):
            predicted[:, j] *= 1+w*(np.interp(p[:, 2],z,factors[:, j])-1)
        return center, dims, factors, w, predicted


def strain(reference, points, triangles):
    """Change of length on each triangle of a fixed triangulation. No coordinate welding."""
    def frame(p):
        a, b, c = p[triangles].transpose(1,0,2)
        return b-a, c-a, np.cross(b-a,c-a)
    u, v, n = frame(reference)
    a, b, m = frame(points)
    dot = lambda x,y: np.einsum('ij,ij->i', x, y)
    d = dot(n,n)
    valid = d>1e-22
    need(np.any(valid) and np.isfinite(points).all(), 'invalid sample')
    f = (dot(a,a)*dot(v,v)+dot(b,b)*dot(u,u)-2*dot(u,v)*dot(a,b))[valid]/d[valid]
    det = dot(m,m)[valid]/d[valid]
    high = .5*(f+np.sqrt(np.maximum(0,f*f-4*det)))
    low = det/np.maximum(high,1e-20)
    return dict(tested=int(valid.sum()), baseline_degenerate=int((~valid).sum()),
                collapsed=int((det<1e-8).sum()), normal_turns=int((dot(n,m)[valid] <= 0).sum()),
                max_ratio=float(np.sqrt(high.max())), min_ratio=float(np.sqrt(low.min())),
                p99=float(np.quantile(np.sqrt(high),.99)), peak_triangle=int(np.flatnonzero(valid)[high.argmax()]))
