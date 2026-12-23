"""Analytic per-corner atlas for the calibration head, independent of pose or body size."""
import numpy as np
from fit_math import need


class Atlas:
    def __init__(self, faces):
        self.faces=faces
        self.data=[]
        self.groups=[]

    def chart(self, name, uv, wrap=False):
        """Complete every face since the previous chart, in mesh loop order."""
        for i in range(len(self.groups),len(self.faces)):
            self.groups.append(name)
            coords=np.array([uv[j] for j in self.faces[i]],float)
            if wrap:
                x=coords[:,0]
                if np.ptp(x)>.5:
                    x[x<.5]+=1
                coords[:,0]=.01+.955*x
            self.data.extend(coords)

    def shell(self, grid, rows, count, until, top):
        lower={v:((i/count+.5),.01+.34*rows[j]/.70) for (i,j),v in grid.items()}
        cap={v:(.18+.164*np.sqrt(max(0.,(1-rows[j])/.30))*np.sin(i*2*np.pi/count),
                .536-.164*np.sqrt(max(0.,(1-rows[j])/.30))*np.cos(i*2*np.pi/count))
             for (i,j),v in grid.items() if rows[j]>=.70}
        cap[top]=(.18,.536)
        original=self.faces
        self.faces=original[:until]
        self.chart('shell',lower,True)
        self.faces=original
        self.chart('crown',cap)

    def collar(self, grid, count, ring, angles):
        border={grid[(i+count//2)%count-count//2,0]:(i/count,.811) for i in range(count)}
        border.update({v:(a,.725) for a,v in zip(angles,ring)})
        self.chart('neck',border,True)

    def concentric(self, name, rings, centre=None):
        """Flatten each wall on its own disc. Radii decrease strictly toward the cavity."""
        slots=('ear.L','ear.R','mouth','eye.L','eye.R','white.L','white.R')
        i=slots.index(name)
        u,v=.433+.157*(i%4),.45+.174*(i//4)
        # Use the circumference to order the seam even for non-spherical lips and eyelids.
        uv={}
        for j,ring in enumerate(rings):
            theta=np.arange(len(ring))*2*np.pi/len(ring)
            radius=.074*(1-.86*j/len(rings))
            uv.update(zip(ring,np.stack([u+radius*np.cos(theta),v+radius*np.sin(theta)],1)))
        if centre is not None:
            uv[centre]=(u,v)
        self.chart(name,uv)

    def disk(self, side, i, ids, centre):
        # Allocate a separate island to each iris layer, pupil and catchlight.
        u=.059+.097*(i+5*side)
        a=np.arange(len(ids))*2*np.pi/len(ids)
        rr=(.045,.041,.028,.016,.011)[i]
        uv=dict(zip(ids,np.stack([u+rr*np.cos(a),.872+rr*np.sin(a)],1)))
        uv[centre]=(u,.872)
        self.chart('iris.'+str(side)+'.'+str(i),uv)

    def strip(self, side, name, lower, upper):
        v0=.931 if name=='brow' else .969
        x=np.linspace(.015+side*.494,.482+side*.494,len(lower))
        if side:
            x=x[::-1]
        uv={i:(u,v0) for i,u in zip(lower,x)}
        uv.update({i:(u,v0+.023) for i,u in zip(upper,x)})
        self.chart(name+'.'+str(side),uv)

    def finish(self):
        need(len(self.faces)==len(self.groups),'incomplete head UV')
        return np.asarray(self.data,dtype='<f4')


def measure_atlas(uv, faces):
    """Independent signed-area check for all fan triangles and per-corner extents."""
    uv=np.asarray(uv,dtype=float)
    need(uv.shape==(sum(map(len,faces)),2) and np.isfinite(uv).all() and
         uv.min()>0 and uv.max()<1, 'invalid head atlas extent')
    tris=[]
    start=0
    for face in faces:
        tris.extend((start,start+j,start+j+1) for j in range(1,len(face)-1))
        start+=len(face)
    a,b,c=uv[np.array(tris)].transpose(1,0,2)
    e,f=b-a,c-a
    signed=(e[:,0]*f[:,1]-e[:,1]*f[:,0])/2
    need(np.min(signed)>1e-10,'flipped or collapsed head UV triangle')
    return dict(triangles=len(signed),min_area=float(signed.min()),coverage=float(signed.sum()))
