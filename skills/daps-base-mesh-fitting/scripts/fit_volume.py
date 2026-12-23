"""Volume-preserving pose correctives on independent evaluated coordinates. No Blender data writes."""
import numpy as np
from fit_math import need,smooth


def unit(v):
    d=np.linalg.norm(v)
    need(d>1.e-9,'collapsed axis')
    return np.asarray(v)/d


def frame(along,normal):
    n=unit(normal)
    v=unit(np.cross(n,along))
    return np.column_stack((unit(np.cross(v,n)),v,n))


def transform(p,M):
    return p@M[:3,:3].T+M[:3,3]


def material_band(points,tri,center,length,local_basis,is_leg=False):
    q=(points-center)@local_basis
    x,y,z=q.T
    reach=length*(.34 if is_leg else .43)
    initial=(np.abs(x)<length*.105)&(np.hypot(y,z)<length*(.205 if is_leg else .31))
    if is_leg:initial&=points[:,0]*center[0]>0
    need(initial.sum()>=10,'insufficient anatomical samples')
    radius=float(np.quantile(np.hypot(y,z)[initial],.90))
    ids=(np.abs(x)<reach*1.16)&(np.hypot(y,z)<1.85*radius)
    if is_leg:ids&=points[:,0]*center[0]>0
    near=np.flatnonzero(ids[tri].all(axis=1))
    need(len(near)>10,'incomplete hinge surface')
    return np.flatnonzero(ids),near,radius,reach


def bend_field(q,h,radius,width,roll,transverse):
    """Bend a regular lattice about the signed hinge. Ease compression on the concave side.
    In the bisector plane the two offset half-lines meet at (0,y/cos(h)). Round the
    outer arc while retaining the hinge tip. The tangent on the inner arc stays positive.
    """
    x,y,z=np.moveaxis(q,-1,0)
    c,s=np.cos(h),np.sin(h)
    need(abs(h)<1.05 and h>=0,'review the flexion range')
    if roll:
        # The author controls set the hand angle. Ease the residual along the radius.
        angle=roll*smooth((x-.05*width)/(.93*width))
        y,z=np.cos(angle)*y-np.sin(angle)*z,np.sin(angle)*y+np.cos(angle)*z
    # Blend an expansion over the loaded cross sections, keeping proximal and distal anchors fixed.
    muscle=1-smooth((np.abs(x)/width-.16)/.84)
    y=y*(1+.72*transverse*muscle)
    z=z*(1+transverse*muscle)
    limit=np.maximum(.91*width,2.08*np.maximum(y,0)*np.tan(h))
    t=np.clip(x/limit,-1,1)
    u=c*x-s*y*t*(1.5-.5*t*t)
    b=(1-c)/max(1.e-9,s)*np.maximum(-y,0)+radius*(.06+.035*s)
    v=(y+s*np.sqrt(u*u+b*b*(1-t*t)**4))/c
    return np.stack((u*c-v*s,u*s+v*c,z),-1)


def volume_layer(rest,skinned,indices,center,local_basis,parent,angle,radius,reach,roll=0.,
                 transverse=None,step=None,outer_strength=.33):
    """A removable after-skin field. The rest mesh, armature matrices and weights are inputs."""
    if angle==0 and roll==0:return skinned.copy()
    xyz=(rest[indices]-center)@local_basis
    h=np.radians(angle)*.5
    # About 20-24 voxels per radius. The field uses the actual rig proportions.
    step=radius/21 if step is None else step
    need(np.isfinite(step) and step>=1e-6 and radius>0 and reach>0,'check voxel pitch')
    start=np.floor(xyz.min(0)/step-1)*step
    stop=np.ceil(xyz.max(0)/step+2)*step
    dims=np.rint((stop-start)/step).astype(int)
    need(np.all(dims>0) and np.all(dims<3_000_000) and np.prod(dims.astype(float))<3_000_000,'check volume footprint')
    # Evaluate only occupied cells, with shared corners cached, exactly equivalent to a dense field.
    cell=(xyz-start)/step
    origin=np.floor(cell).astype(int)
    offsets=np.array([(i,j,k) for i in (0,1) for j in (0,1) for k in (0,1)])
    ijk=origin[:,None,:]+offsets[None,:,:]
    need((ijk>=0).all() and (ijk<dims).all(),'field bounds')
    nodes,inv=np.unique(ijk.reshape(-1,3),return_inverse=True,axis=0)
    fract=(cell-origin)[:,None,:]
    weights=np.where(offsets[None,:,:],fract,1-fract).prod(2)
    if transverse is None:transverse=.06*np.sin(h)**2
    source=start+nodes*step
    delta=bend_field(source,h,radius,reach,np.radians(roll),transverse)-source
    updated=xyz+(delta[inv.reshape(-1,8)]*weights[:,:,None]).sum(1)
    moved=transform(center+updated@local_basis.T,parent)
    w=1-smooth((np.abs(xyz[:,0])/reach-.58)/.42)
    # Keep the convex tip and the author's secondary joint motion. Correct primarily the inner fold.
    need(0<=outer_strength<=1,'check convex-side contribution')
    w*=outer_strength+(1-outer_strength)*smooth((xyz[:,1]/radius+.81)/.88)
    if not roll:w*=smooth(angle/45)
    out=skinned.copy()
    out[indices]+=w[:,None]*(moved-out[indices])
    return out


def closed_band(vertices,triangles,center,direction,width):
    """Seal the two free ends of a connected piece of skin. Keep exactly this material set in motion."""
    from collections import Counter
    t=(vertices-center)@direction
    for extent in (1.0,.95,.9,.85,.8,.75):
        tr=triangles[(np.abs(t[triangles]).mean(1)<=extent*width)]
        cnt=Counter((i,j) for f in tr for i,j in zip(f,np.roll(f,-1)))
        if not tr.size or any(w!=1 for w in cnt.values()):continue
        edges=[(a,b) for a,b in cnt if (b,a) not in cnt]
        out={a:b for a,b in edges}
        if len(out)!=len(edges) or len(set(out.values()))!=len(out):continue
        loops=[]
        while out:
            key=min(out)
            row=[key]
            while out[row[-1]]!=key:row.append(out.pop(row[-1]))
            out.pop(row[-1])
            loops.append(np.array(row))
        if len(loops)!=2 or any(len(q)<5 for q in loops):continue
        if min(t[q].mean() for q in loops)>=0 or max(t[q].mean() for q in loops)<=0:continue
        if any(np.abs(t[q]).min()<.32*width for q in loops):continue
        def measure(p):
            def det(x,y,z):return np.sum(np.cross(x,y)*z)
            a,b,c=(p[index]-center for index in tr.T)
            value=det(a,b,c)
            for row in loops:
                w=p[row]-center
                value+=det(np.roll(w,-1,axis=0),w,w.mean(0))
            return abs(float(value))*1e6/6
        return measure,loops
    raise ValueError('could not isolate a two-ended surface band')


def voxel_count(points,tri,center,basis,radius,N=42):
    """Independent odd/even ray count on an isotropic ball in moving tissue coordinates."""
    scale=radius/N
    p=(points-center)@basis/scale
    # Orthographic grid in the bending plane, rays along the hinge axis.
    faces=p[tri]
    lo=faces[:,:,:2].min(1);hi=faces[:,:,:2].max(1)
    faces=faces[((lo<=N)&(hi>=-N)).all(1)]
    size=2*N
    shift=np.array([.42113,.53723,.61221])
    grid=np.zeros((size,size,size+1),np.uint8)
    for a,b,c in faces:
        x,y=b-a,c-a
        det=x[0]*y[1]-x[1]*y[0]
        if abs(det)<1.e-10:continue
        low=np.maximum(-N,np.ceil(np.minimum(np.minimum(a,b),c)[:2]-shift[:2]).astype(int))
        high=np.minimum(N,np.floor(np.maximum(np.maximum(a,b),c)[:2]-shift[:2]).astype(int)+1)
        if (low>=high).any():continue
        u,v=np.mgrid[low[0]:high[0],low[1]:high[1]]
        dx,dy=u+shift[0]-a[0],v+shift[1]-a[1]
        i,j=(dx*y[1]-dy*y[0])/det,(dy*x[0]-dx*x[1])/det
        ok=(i>=0)&(j>=0)&(i+j<1)
        z=np.clip(np.ceil((a[2]+x[2]*i+y[2]*j)[ok]-shift[2]).astype(int)+N,0,size)
        grid[u[ok]+N,v[ok]+N,z]^=1
    axes=np.arange(-N,N)
    inside=(axes[:,None,None]+shift[0])**2+(axes[None,:,None]+shift[1])**2+(axes[None,None,:]+shift[2])**2<=N*N
    occupied=np.bitwise_xor.accumulate(grid,axis=2)[:,:,:-1].astype(bool)&inside
    return dict(occupied=int(occupied.sum()),ml=float(occupied.sum()*scale**3*1e6),voxel_mm=scale*1000)


def shoulder_field(rest,posed,joint,side,upper_length,clavicle,upper,step=None):
    """Transport tissue through the axillary fold with the actual shoulder and clavicle frames.
    No weights or additional joints. The coefficients below are local to normalized arm length.
    """
    L=upper_length
    relative=np.linalg.inv(clavicle)@upper
    # Shortest rest-to-pose rotation in the clavicle frame. The axis is the author's evaluated swing.
    R=relative[:3,:3]
    turn=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])
    if np.linalg.norm(turn)<1.e-7:return posed
    rotation=unit(turn)
    angle=np.arccos(np.clip((R.trace()-1)/2,-1,1))
    v=(rest-joint)/L
    x,y,z=v.T
    x=x*side
    mask=(1-smooth((x-.385)/.24))*smooth((x+.32)/.22)*(1-smooth((np.abs(y)-.21)/.21))*(1-smooth((-z-.36)/.36))
    mask*=1-smooth((z-.28)/.14)
    mask*=smooth((rest[:,0]*side)/(.33*L))
    # Light loads around or above the T pose retain the native deltoid and axillary contours.
    mask*=smooth((angle-np.radians(4.))/np.radians(33.))
    ids=np.flatnonzero(mask>0)
    xyz=v[ids]
    if len(ids)==0:return posed
    pitch=step or 1./64.
    start=np.floor(xyz.min(0)/pitch-1)*pitch
    cell=(xyz-start)/pitch
    origin=np.floor(cell).astype(int)
    offsets=np.array([(i,j,k) for i in (0,1) for j in (0,1) for k in (0,1)])
    ijk=origin[:,None,:]+offsets[None,:,:]
    nodes,inv=np.unique(ijk.reshape(-1,3),return_inverse=True,axis=0)
    fract=(cell-origin)[:,None,:]
    weights=np.where(offsets[None,:,:],fract,1-fract).prod(2)
    vox=start+nodes*pitch
    a,b,c=vox.T
    theta=np.arctan2(-c,side*a)
    load=np.where(theta>=0,smooth((1.94-theta)/1.99),smooth((theta+2.58)/2.42))
    phi=angle*load
    q=vox*np.cos(phi[:,None])+np.cross(rotation,vox)*np.sin(phi[:,None])+(
        vox@rotation)[:,None]*rotation*(1.-np.cos(phi[:,None]))
    target=xyz+((q-vox)[inv.reshape(-1,8)]*weights[:,:,None]).sum(1)
    world=transform(joint+L*target,clavicle)
    out=posed.copy()
    out[ids]+=(world-out[ids])*mask[ids,None]
    return out
