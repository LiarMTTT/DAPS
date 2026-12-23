"""Read-only measurements for two overlapping open boundaries. Blender-independent geometry in metres."""
from collections import Counter, defaultdict
import numpy as np
from fit_math import need


def boundary_from_seed(vertices, faces, seed, rear, count):
    """Trace one explicitly reviewed opening. Eyelids, ears and mouth may have their own rims."""
    count_edges=Counter((a,b) for f in faces for a,b in zip(f,(*f[1:],f[0])))
    next_index=defaultdict(list)
    for (a,b),n in count_edges.items():
        if (b,a) not in count_edges:
            need(n==1 and a!=b,'invalid boundary edge')
            next_index[a].append(b)
    ids=[int(seed)]
    while True:
        options=next_index[ids[-1]]
        need(len(options)==1,'expected one oriented head rim')
        j=int(options[0])
        if j==ids[0]:
            break
        need(j not in ids and len(ids)<count,'unexpected branched rim')
        ids.append(j)
    need(len(ids)==count and rear in ids and len(set(ids))==count,'head opening fingerprint mismatch')
    p=vertices[ids]
    need(p[1,0]>p[0,0] and p[0,1]<p[ids.index(rear),1] and p[:,0].min()<0<p[:,0].max(),
         'confirm front and back, local +X toward the character left')
    return ids


def align_head(world, rim, crown, heads, axis_y, floor=0.):
    """Set only uniform scale and translation. Use the Basis for this calibration."""
    need(len(rim)>=6 and len(set(rim))==len(rim) and min(rim)>=0 and max(rim)<len(world),'invalid opening')
    need(np.isfinite(axis_y) and np.ptp(world[:,2])>1e-5 and np.isfinite(world).all() and 4<=heads<=11 and 0<crown-floor<4,'check scale, floor and head ratio')
    scale=(crown-floor)/heads/np.ptp(world[:,2])
    center_y=(world[rim,1].max()+world[rim,1].min())*.5
    T=np.eye(4)
    T[:3,:3]*=scale
    T[:3,3]=[0,axis_y-center_y*scale,crown-world[:,2].max()*scale]
    return T


def ring_samples(points, spacing=.001):
    """Inspect every edge, including the end vertices. No points are added to either asset."""
    v=np.asarray(points,dtype=float)
    need(v.ndim==2 and v.shape[1]==3 and len(v)>=6 and np.isfinite(v).all(),'bad opening')
    d=np.roll(v,-1,axis=0)-v
    length=np.linalg.norm(d,axis=1)
    need(0<spacing<=.002 and length.min()>1e-7 and length.max()<.12,'review rim and sampling distance')
    n=np.ceil(length/spacing).astype(int)
    i=np.repeat(np.arange(len(v)),n)
    j=np.arange(len(i))-(np.cumsum(n)-n)[i]
    return v[i]+(j/n[i])[:,None]*d[i]


def shell_band(t,ring,rows):
    """Limit the measurement to the connected underside. Teeth, tongue and eyes are separate."""
    tri=np.asarray(t,dtype=np.int32)
    need(1<=rows<=12 and tri.ndim==2 and tri.shape[1]==3 and 0<=tri.min() and
         set(ring).issubset(tri.ravel()),'review connected shell')
    selected=np.zeros(tri.max()+1,bool)
    selected[ring]=True
    for _ in range(rows):
        selected[tri[selected[tri].any(1)].ravel()]=True
    return selected[tri].all(1)
