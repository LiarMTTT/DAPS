"""Closed, directed skin sections along real face borders; never sort free vertices by distance."""
from collections import defaultdict
import numpy as np
from fit_math import need


class Sections:
    def __init__(self, xyz, faces):
        self.p = xyz
        # A section vertex is bound to an exact original edge and its incident faces.
        self.edges = defaultdict(list)
        for i, f in enumerate(faces):
            for a, b in zip(f, (*f[1:], f[0])):
                self.edges[tuple(sorted((int(a), int(b))))].append(i)
        self.ids = np.array(list(self.edges), dtype=np.int32)
        self.edge_faces = list(self.edges.values())

    def trace(self, axis, value, centre, scope):
        p, ids = self.p, self.ids
        # Avoid a cut which passes through a vertex or lies on a polygon edge.
        value = float(value)
        for j in range(12):
            if np.min(np.abs(p[:, axis]-value)) > 2.e-8:
                break
            value += 1.03e-6
        else:
            raise ValueError('ambiguous section plane '+scope)
        cuts = np.flatnonzero((p[ids[:,0],axis]>value) != (p[ids[:,1],axis]>value))
        bins = defaultdict(list)
        for k in cuts:
            for face in self.edge_faces[k]:
                bins[face].append(int(k))
        adj = defaultdict(list)
        for face, keys in bins.items():
            if len(keys)==2:
                a,b = keys
                adj[a].append(b)
                adj[b].append(a)
        remain = set(map(int,cuts))
        loops = []
        axes = [0,1] if axis==2 else [1,2]
        while remain:
            seed = min(remain)
            component, todo = set(), [seed]
            while todo:
                i=todo.pop()
                if i not in component:
                    component.add(i)
                    todo.extend(adj[i])
            remain-=component
            if len(component)<5 or any(len(adj[k])!=2 for k in component):
                continue
            path = [seed]
            while len(path)<len(component):
                nxt = [a for a in adj[path[-1]] if a not in path]
                if not nxt:
                    break
                path.append(nxt[0])
            if len(path)!=len(component) or path[0] not in adj[path[-1]]:
                continue
            ab = ids[path]
            a,b = p[ab[:,0]],p[ab[:,1]]
            t = (value-a[:,axis])/(b[:,axis]-a[:,axis])
            ring = a+(b-a)*t[:,None]
            r = ring[:,axes]
            mid = np.array(centre)[axes]
            near = (r.min(0)<=mid)&(r.max(0)>=mid)
            if not np.all(near):
                continue
            # Ray parity, avoid accidentally measuring the arm or the opposite thigh.
            s = np.roll(r,-1,axis=0)
            cross = (r[:,1]>mid[1])!=(s[:,1]>mid[1])
            ray = r[cross]+(s[cross]-r[cross])*((mid[1]-r[cross,1])/(s[cross,1]-r[cross,1]))[:,None]
            if np.count_nonzero(ray[:,0]>mid[0])%2 == 0:
                continue
            area = .5*np.sum(r[:,0]*s[:,1]-s[:,0]*r[:,1])
            order = np.arange(len(ring)) if area>=0 else np.arange(len(ring))[::-1]
            order = np.roll(order,-np.argmin(ring[order,1]))
            loops.append(dict(axis='XYZ'[axis],plane_m=value, origin='front (-Y)',direction='CCW in '+('XY' if axis==2 else 'YZ'),
                              first_cm=float(100*np.ptp(r[:,0])),second_cm=float(100*np.ptp(r[:,1])),
                              length_cm=float(100*np.linalg.norm(r-s,axis=1).sum()),area_cm2=float(abs(area)*10000),
                              samples=[[int(ab[j,0]),int(ab[j,1]),round(float(t[j]),9)] for j in order]))
        need(len(loops)==1, f'{scope}: expected one closed section enclosing anchor, found {len(loops)}')
        return loops[0]

    def measure(self, anchors):
        out = {}
        a = anchors
        hip = (a['hip.L']+a['hip.R'])/2
        arm = (a['shoulder.L']+a['shoulder.R'])/2
        def around(label, axis, point, span, jumps=(0, .005, -.005, .012, -.012)):
            error=None
            for q in jumps:
                try:
                    result=self.trace(axis, point[axis]+span*q,point,label)
                    result['offset_m']=float(result['plane_m']-point[axis])
                    out[label]=result
                    return
                except ValueError as e:
                    error=e
            raise error
        for label,fraction in (('seat',.005),('waist',.30),('ribs',.67)):
            point=hip+(arm-hip)*fraction
            around(label,2,point,arm[2]-hip[2])
        for side in ('L','R'):
            key=lambda k: a[k+'.'+side]
            for label,axis,i,j,f in (('thigh',2,'hip','knee',.35),('knee',2,'knee','ankle',0),
                                     ('ankle',2,'ankle','knee',.06),('biceps',0,'shoulder','elbow',.38),
                                     ('elbow',0,'elbow','wrist',0),('wrist',0,'wrist','elbow',.04)):
                p,q=key(i),key(j)
                around(label+'.'+side,axis,p+(q-p)*f,q[axis]-p[axis])
        return out
