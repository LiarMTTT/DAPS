"""Measured orthographic proportions on an existing two-sided T pose. Distances in mm."""
import numpy as np


def check(ok, why):
    if not ok:
        raise ValueError(why)


def ramp(x,a,b):
    check(np.isfinite([a,b]).all() and b>a, 'bad blend interval')
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def smooth_curve(x,knots,values):
    """Shape-preserving interpolation with a linear tangent at each end."""
    u,v,a=(np.asarray(t,float) for t in (knots,values,x))
    check(u.ndim==v.ndim==1 and len(u)==len(v)>=2 and np.all(np.diff(u)>0),'unordered slice')
    check(np.isfinite(u).all() and np.isfinite(v).all() and np.isfinite(a).all(),'non-finite curve')
    gap=np.diff(u); d=np.diff(v)/gap
    tang=np.r_[d[0],np.zeros(len(u)-2),d[-1]]
    l,r=d[:-1],d[1:]
    aa,bb=2*gap[1:]+gap[:-1],gap[1:]+2*gap[:-1]
    tang[1:-1]=np.divide((aa+bb)*l*r,aa*r+bb*l,out=np.zeros_like(l),where=l*r>0.)
    i=np.clip(np.searchsorted(u,a,side='right')-1,0,len(u)-2)
    t=np.clip((a-u[i])/gap[i],0.,1.)
    out=v[i]+t*t*(3.-2.*t)*(v[i+1]-v[i])+gap[i]*t*(1.-t)*((1.-t)*tang[i]-t*tang[i+1])
    return out+np.minimum(a-u[0],0.)*tang[0]+np.maximum(a-u[-1],0.)*tang[-1]


def intersections(p,edges,level,axis):
    a,b=edges.T
    hit=(p[a,axis]>level)!=(p[b,axis]>level)
    lo,hi=p[a[hit]],p[b[hit]]
    return lo+(hi-lo)*((level-lo[:,axis])/(hi[:,axis]-lo[:,axis]))[:,None]


def bounds(points,edges,levels,axis,window,axes):
    points=np.asarray(points,float); edges=np.asarray(edges)
    check(axis in (0,1,2) and len(axes)>0 and all(a in (0,1,2) and a!=axis for a in axes),'bad section axes')
    check(np.isfinite(points).all() and points.ndim==2 and points.shape[1]==3,'bad positions')
    check(edges.ndim==2 and len(edges)>0 and edges.shape[1]==2 and edges.dtype.kind in 'iu'
          and edges.min()>=0 and edges.max()<len(points),'bad edges')
    rows=[]
    for s in levels:
        part=intersections(points,edges,s,axis)
        part=part[window(part,s)]
        check(len(part)>3,'insufficient section coverage at '+str(s))
        rows.append([q for k in axes for q in (part[:,k].min(),part[:,k].max())])
    check(bool(rows), "missing sections")
    return np.asarray(rows)


def match(x,at,levels,before,after):
    """Map the section centre and radius separately, retaining the actual cross section."""
    a,b=(np.asarray(t,float) for t in (before,after))
    check(a.shape==b.shape==(len(levels),2) and np.isfinite(a).all() and np.isfinite(b).all(),'section shape')
    sw,tw=(t[:,1]-t[:,0] for t in (a,b))
    check((sw>0.).all() and (tw>0.).all(),'collapsed section')
    ratio=tw/sw
    check(np.all((ratio>.34)&(ratio<2.15)), 'check section units, pose and occlusion')
    q=np.clip(at,levels[0],levels[-1])
    k=smooth_curve(q,levels,ratio)
    shift=smooth_curve(q,levels,b.mean(1)-a.mean(1)*ratio)
    return x*k+shift


def skin_map(indices,weights,rest,posed):
    """Get a per-point affine map from the actual linear armature, including unweighted points."""
    w=np.asarray(weights,dtype=float)
    check(w.ndim==2 and w.size>0 and w.shape[1]==len(indices) and np.isfinite(w).all() and w.min()>=0.,'bad native weights')
    check(rest.keys()==posed.keys(),'incomplete pose matrices')
    active=[(i,k) for i,k in enumerate(indices) if k in rest]
    check(active and len(set(indices))==len(indices),'no unique deform channels')
    neutral=np.asarray([rest[k] for _,k in active],float)
    current=np.asarray([posed[k] for _,k in active],float)
    for field in [neutral,current]:
        check(field.shape==(len(active),4,4) and np.isfinite(field).all() and
              np.allclose(field[:,3,:],[0,0,0,1]) and (np.abs(np.linalg.det(field))>1.e-12).all(),'bad bone transform')
    # Preserve each host transform's native precision and operation order.
    mat=np.array([np.asarray(posed[k])@np.linalg.inv(rest[k]) for _,k in active])
    check(mat.shape[1:]==(4,4) and np.isfinite(mat).all(),'bad armature matrices')
    use=w[:,[i for i,_ in active]]
    total=use.sum(1)
    M=(use@mat.reshape(len(mat),-1)).reshape(-1,4,4)
    M/=np.where(total>1.e-9,total,1.)[:,None,None]
    M[total<=1.e-9]=np.eye(4)
    check(np.all(np.linalg.det(M[:,:3,:3])>1.e-5),'ill-conditioned skin')
    return M


def affine(M,p):
    return np.einsum('nij,nj->ni',M[:,:3,:3],p)+M[:,:3,3]


def unpose_offset(M,displayed,goal):
    """Residual only. Insert in mesh-local space directly before the original Armature."""
    check(M.shape==(len(goal),4,4) and goal.shape==displayed.shape==(len(goal),3),'bad offset input')
    check(np.isfinite(M).all() and np.isfinite(displayed).all() and np.isfinite(goal).all(),'bad pose')
    check(len(goal)>0 and np.all(np.linalg.det(M[:,:3,:3])>1.e-5),'singular skin')
    delta=np.linalg.solve(M[:,:3,:3],(goal-displayed)[:,:,None])[:,:,0]
    check(np.max(abs(affine(M,delta)-M[:,:3,3]-(goal-displayed)))<1.e-6,'skin inverse failed')
    return delta


def distortion(rest,shape,tri):
    def norm(p):
        a,b,c=p[tri].transpose(1,0,2)
        n=np.cross(b-a,c-a)
        d=np.linalg.norm(n,axis=1)
        return n/np.maximum(d[:,None],1.e-12),d
    u,s=norm(rest); v,t=norm(shape)
    check(np.isfinite(s).all() and np.isfinite(t).all(),'non-finite triangles')
    ok=s>.002
    check(ok.any() and np.isfinite(t).all(),'no valid triangles')
    cos=np.sum(u*v,axis=1)
    d=t[ok]/s[ok]
    return dict(sampled=int(ok.sum()),tiny=int((~ok).sum()),flips=np.flatnonzero((cos<0.)&ok).tolist(),
                area_percentiles=np.percentile(d,[0,1,50,99,100]).tolist(),min_cos=float(cos[ok].min()))
