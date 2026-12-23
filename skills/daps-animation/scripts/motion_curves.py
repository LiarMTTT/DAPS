"""Time-aware cubic channels for native editable curves. Values and times are caller supplied."""
import bisect
import math


def need(value,text):
    if not value:
        raise ValueError(text)


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def slopes(t, y):
    need(len(t)>=2 and len(t)==len(y) and all(number(v) for v in (*t,*y)), 'invalid key sequence')
    h=[b-a for a,b in zip(t,t[1:])]
    need(all(q>0 for q in h),'duplicate or reversed key times')
    delta=[(b-a)/dt for a,b,dt in zip(y,y[1:],h)]
    tangent=[0.]
    for i in range(1,len(y)-1):
        left,right=delta[i-1:i+1]
        if left*right<=0:
            tangent.append(0.)
        else:
            u,v=2*h[i]+h[i-1],h[i]+2*h[i-1]
            tangent.append((u+v)/(u/left+v/right))
    tangent.append(0.)
    return tangent


class Channel:
    def __init__(self, frames, values):
        self.frames=list(frames)
        self.values=list(values)
        self.tangents=slopes(self.frames,self.values)

    def at(self, frame, linear=False):
        need(number(frame),'nonfinite time')
        t,y,m=self.frames,self.values,self.tangents
        if frame<=t[0]:return y[0]
        if frame>=t[-1]:return y[-1]
        i=bisect.bisect_right(t,frame)-1
        h=t[i+1]-t[i]
        a=(frame-t[i])/h
        if linear:return (1-a)*y[i]+a*y[i+1]
        return ((1+2*a)*(1-a)**2*y[i]+a*(1-a)**2*h*m[i]
                +a*a*(3-2*a)*y[i+1]-a*a*(1-a)*h*m[i+1])

    def handles(self,i):
        t,y,m=self.frames,self.values,self.tangents
        left=(t[i]-t[i-1])/3 if i else (t[1]-t[0])/3
        right=(t[i+1]-t[i])/3 if i+1<len(t) else left
        return (t[i]-left,y[i]-left*m[i]),(t[i]+right,y[i]+right*m[i])

    def bezier(self,fcurve):
        keys=fcurve.keyframe_points
        need(len(keys)==len(self.frames),'wrong curve length')
        for i,k in enumerate(keys):
            need(abs(k.co[0]-self.frames[i])<.0001 and abs(k.co[1]-self.values[i])<.00005,'wrong curve identity')
            k.interpolation='BEZIER'
            k.handle_left_type=k.handle_right_type='ALIGNED'
            k.handle_left,k.handle_right=self.handles(i)
        fcurve.update()


def table(rows):
    """Return the evaluation function for a sparse vector-valued key dictionary."""
    frames=sorted(rows)
    need(len(frames)>=2 and len({len(v) for v in rows.values()})==1 and rows[frames[0]],'bad pose dimensions')
    channels=[Channel(frames,col) for col in zip(*(rows[i] for i in frames))]
    return lambda frame: [c.at(frame) for c in channels]


def unwrap(angle,prior):
    if prior is None:return angle
    return prior+math.remainder(angle-prior,2*math.pi)


def retarget_point(point,source_origin,source_basis,target_origin,target_basis,scale):
    """Map an endpoint using explicitly supplied orthonormal local axes, basis vectors as rows."""
    def dot(x,y):return sum(a*b for a,b in zip(x,y))
    def vec(x):return len(x)==3 and all(number(a) for a in x)
    need(number(scale) and scale>0 and all(vec(v) for v in (point,source_origin,target_origin)),'invalid transfer')
    for axes in [source_basis,target_basis]:
        need(len(axes)==3 and all(vec(v) for v in axes) and
             all(abs(dot(u,v)-float(i==j))<1.e-5 for i,u in enumerate(axes) for j,v in enumerate(axes)),
             'non-orthogonal reference frame')
        a,b,c=axes
        need(dot([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],c)>.9999,
             'mirrored reference frame')
    v=[a-b for a,b in zip(point,source_origin)]
    local=[dot(v,u)*scale for u in source_basis]
    return [target_origin[i]+sum(local[j]*target_basis[j][i] for j in range(3)) for i in range(3)]
