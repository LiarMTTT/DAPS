"""Original untextured anime calibration head. Open neck, separate eyes, recessed socket and oral walls.
All walks index this head only. No input character face or nearest transfer is used.
"""
import math
import numpy as np
from fit_math import cubic, need, scalar
from fit_head_uv import Atlas

PROFILES = {
    'neutral': {},
    'M1': {'jaw':.69, 'eyes':-.78, 'nose':.48, 'mouth':.38, 'brow':-.77,
           'temple':.08, 'eye_gap':-.16, 'chin':.6, 'lip_z':.18},
    'F1': {'jaw':-.59, 'eyes':.73, 'nose':-.50, 'mouth':-.44, 'brow':.59,
           'temple':.55, 'eye_gap':.20, 'chin':-.38, 'lip_z':-.20}
}


def profile(name, controls):
    need(name in PROFILES and set(controls)<=set(PROFILES['F1']), 'unsupported head profile or controls')
    return {**PROFILES[name],**controls}

N = 96
ROWS = np.array([0,.025,.05,.075,.10,.125,.14,.15,.16,.172,.182,.19,.205,.23,.25,
                 .275,.30,.325,.34,.355,.375,.397,.42,.444,.465,.483,.50,.525,
                 .55,.58,.61,.64,.67,.70,.73,.76,.79,.82,.85,.88,.91,.94,.962,.98,.992,.998])
LEVELS = [0,.055,.155,.23,.32,.40,.51,.62,.71,.80,.89,.96,.993,1]
RADIUS = [.287,.301,.319,.342,.359,.364,.364,.368,.362,.334,.27,.168,.071,0]
FRONT = [.405,.438,.461,.461,.462,.458,.457,.446,.419,.375,.302,.204,.122,.067]
BACK = [.302,.32,.341,.355,.372,.381,.385,.382,.367,.333,.269,.157,.036,-.067]
MATERIALS = ('shell','liner','socket','white','iris','pupil','glint','lip','inside','ear','brow','cap')


def make_head(neck_ring, height, head_size, config, blink=0., mouth_open=0., reference_ring=None,
              smile=0., gaze=0., uv_out=None):
    """Offsets are in head heights, X left, -Y forward. Keep the interface exact."""
    need(set(config) <= set(PROFILES['F1']), 'unsupported face control')
    jaw, eyes, nose, mouth = (scalar(config.get(k,0),-1,1,k) for k in ('jaw','eyes','nose','mouth'))
    brow, temple, eye_gap, chin, lip_z = (scalar(config.get(k,0),-1,1,k) for k in
                                          ('brow','temple','eye_gap','chin','lip_z'))
    scalar(blink,0,1,'blink')
    scalar(mouth_open,0,1,'open')
    scalar(smile,0,1,'smile')
    scalar(gaze,-1,1,'gaze')
    if reference_ring is None:
        reference_ring=neck_ring
    base = np.array([0,reference_ring[:,1].mean(),height-head_size])
    p, f, material, lines = [], [], [], {}
    atlas=Atlas(f) if uv_out is not None else None
    def point(co):
        p.append(co)
        return len(p)-1
    def face(v, kind):
        f.append(tuple(v))
        material.append(MATERIALS.index(kind))
    def bridge(a,b,kind):
        need(len(a)==len(b), 'ring count')
        for j in range(len(a)):
            i=(j+1)%len(a)
            face([a[j],a[i],b[i],b[j]],kind)
    def fill(a,kind):
        c=point(np.mean([p[j] for j in a],0))
        for j in range(len(a)):
            face([a[j-1],a[j],c],kind)
    def line(key, ids, about):
        lines[key]=dict(ids=list(ids),direction=about)
    # Rows are densest at the lids and lips. Warp each cut's sides continuously into the cheek.
    def surface(i,t,lift=0):
        i = np.asarray(i,float)
        t = np.asarray(t,float)
        a=(i+N/2)%N-N/2
        theta=a*(2*np.pi/N)
        sin,cos = np.sin(theta),np.cos(theta)
        v=np.abs(a)
        u=np.clip((v-7.5)/5.5,-1,1)
        eye_weight=np.clip(np.minimum(v/2,(17-v)/4),0,1)*np.clip((.123-np.abs(t-.41))/.052,0,1)
        lid=np.clip(1-u*u,0,1)**.68*.90+.10
        aperture=np.clip(t-.41,-.055,.055)
        eye_s=t+.011+(.009-.008*brow)*u*(1-blink)+aperture*(lid*(1.11+.29*eyes)*(1-.962*blink)-1)-.020*blink
        lip_weight=np.clip((8-v)/3,0,1)*np.clip(np.minimum((t-.035)/.125,(.25-t)/.068),0,1)
        smirk=np.minimum(v/5,1)**2
        dt=np.clip(t-.171,-.011,.011)
        lip_s=t+(.0005+.026*smile)*smirk+dt*((1-.58*smirk)*(.52+mouth_open*2.45)-1)-.018*mouth_open+.010*lip_z
        z=t+eye_weight*(eye_s-t)+lip_weight*(lip_s-t)
        z+=np.clip(1-t/.65,0,1)*(.183*(1-cos)+.058*sin*sin)*(1-np.clip((cos-.15)/.50,0,1)*np.clip(t/.35,0,1))
        z+=.065*np.maximum(cos,0)*np.exp(-((t-.70)/.132)**2)*np.clip((t-.5)/.11,0,1)
        tx=t+eye_weight*(.41-t)+lip_weight*(.171-t)
        x=cubic(tx,LEVELS,RADIUS)*sin
        x*=1+jaw*.165*np.clip(1-tx/.36,0,1)+(.12*mouth-.13+.11*smile)*lip_weight
        x*=1+temple*.063*np.exp(-((tx-.62)/.23)**2)
        x+=np.sign(a)*.012*eye_gap*eye_weight
        x+=np.sign(a)*np.clip((7.5-v)*.003,-.015,.015)*np.clip(np.minimum(v/2,(18-v)/5),0,1)*np.clip((.20-np.abs(t-.41))/.105,0,1)
        # Independent lateral narrowing low in the frontal jaw.
        x*=1-(.19-.06*chin)*np.maximum(cos,0)**2*np.clip(1-tx/.29,0,1)
        front,back=cubic(t,LEVELS,FRONT),cubic(t,LEVELS,BACK)
        y=(back-front)/2-(front+back)/2*cos
        y-=np.exp(-((t-.267-.008*nose)/.045)**2-(v/1.85)**2)*.049*(1+.48*nose)
        y-=.024*chin*np.maximum(cos,0)**2*np.exp(-(t/.101)**2)
        y-=np.exp(-((t-.331)/.110)**2-(v/1.5)**2)*.022
        y-=.014*np.exp(-((t-.176)/.048)**2-(v/4.7)**2)
        y+=.022*np.exp(-((t-.41)/.075)**2-((v-7.5)/5.3)**2)
        y-=.016*np.exp(-((t-.331)/.06)**2-((v-8)/5.)**2)
        return np.stack((x,y-lift,z),axis=-1)
    def coords(us,ts,depth=0.):
        return [point(x) for x in surface(np.asarray(us),np.asarray(ts),depth)]
    # Each cut excludes full cells. Inner loops are labelled separately from the outer landmarks.
    openings = [('mouth',-5,5,8,10),('eye.L',2,13,19,24),('eye.R',-13,-2,19,24),
                ('ear.L',20,28,4,17),('ear.R',-28,-20,4,17)]
    grid={}
    for j,t in enumerate(ROWS):
        ii=[i for i in range(-N//2,N//2) if not any(a<i<b and c<j<d for _,a,b,c,d in openings)]
        for i,id_ in zip(ii,coords(ii,np.full(len(ii),t))):
            grid[i,j]=id_
    def at(i,j):
        return grid[(i+N//2)%N-N//2,j]
    for j,t in enumerate(ROWS[:-1]):
        if t==.70:
            shell_end=len(f)
        for i in range(-N//2,N//2):
            if any(a<=i<b and c<=j<d for _,a,b,c,d in openings):
                continue
            kind='cap' if t>=.70 else 'shell'
            face([at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)],kind)
    top=point([0.,-.067,1.])
    for i in range(N):
        face([at(i,len(ROWS)-1),at(i+1,len(ROWS)-1),top],'cap')
    if atlas:
        atlas.shell(grid,ROWS,N,shell_end,top)
    line('jaw',[at(i,0) for i in range(-20,21)],'right angle via chin to left angle')
    line('brow_to_nose',[at(0,j) for j in range(28,11,-1)],'glabella to nasal tip')
    # Match the actual neck border in its declared order. No body vertex is merged or moved.
    ring=[point(v) for v in (neck_ring-base)/head_size]
    # Derive the zipper from the neutral border only. Animated or resized necks must not change face indices.
    angles=np.unwrap(np.arctan2((reference_ring-base)[:,0],-(reference_ring-base)[:,1]))
    angles=np.round((angles-angles[0])/(2*np.pi),12)
    need(np.all(np.diff(angles)>0) and angles[-1]<1, 'joint ring order or direction')
    line('neck',ring,'front to character left, closed')
    n=len(ring); i=j=0
    while i<n or j<N:
        a=ring[i%n]; b=at(j,0)
        u=angles[i+1] if i+1<n else (1 if i<n else 2)
        v=(j+1)/N if j<N else 2
        if abs(u-v)<.28/N:
            face([a,ring[(i+1)%n],at(j+1,0),b],'liner')
            i+=1;j+=1
        elif u<v:
            face([a,ring[(i+1)%n],b],'liner')
            i+=1
        else:
            face([a,at(j+1,0),b],'liner')
            j+=1
    if atlas:
        atlas.collar(grid,N,ring,angles)
    for label,a,b,c,d in openings:
        lower=[at(i,c) for i in range(a,b+1)]
        upper=[at(i,d) for i in range(a,b+1)]
        ids=lower+[at(b,j) for j in range(c+1,d)]+upper[::-1]+[at(a,j) for j in range(d-1,c,-1)]
        strips=[ids]
        if label.startswith('ear'):
            sign=1 if a>0 else -1
            # One continuous, recessed fold from the side of the head. No intersecting ear primitive.
            line(label,[at(20*sign,j) for j in range(c,d+1)],'lobe upwards')
            rim=np.array([p[j] for j in ids])
            y0,z0=rim[:,1].mean(),rim[:,2].mean()
            theta=np.unwrap(np.arctan2((rim[:,2]-z0)/.10,(rim[:,1]-y0)/.087))
            ideal=theta[0]+sign*2*np.pi*np.arange(len(rim))/len(rim)
            theta=.5*(theta+ideal)
            prev=ids
            for side,diam,mat in ((.366,.84,'shell'),(.390,1.,'shell'),(.409,.85,'shell'),
                                  (.416,.69,'shell'),(.404,.55,'ear'),(.384,.38,'ear')):
                layer=[point(np.array([sign*(side+.011*np.sin(t)*diam),
                                       y0+.059*np.cos(t)*diam+.017*np.sin(t)*diam,
                                       z0+.092*np.sin(t)*diam])) for t in theta]
                bridge(prev,layer,mat)
                strips.append(layer)
                prev=layer
            fill(prev,'ear')
            if atlas:
                atlas.concentric(label,strips,len(p)-1)
            continue
        direction='right corner to left corner' if label=='mouth' else 'inner to outer'
        for part,vs in [('lower',lower),('upper',upper)]:
            line(label+'.'+part,vs[::-1] if label=='eye.R' else vs,direction)
        rim=np.array([p[i] for i in ids])
        center=rim.mean(0)
        if label=='mouth':
            layers=[(.968,.83,.0005,'lip'),(.94,.72,.010,'lip'),(1.01,1.45,.055,'inside'),
                    (1.15,1.85,.115,'inside'),(.94,1.55,.175,'inside')]
        else:
            layers=[(.969,.88,.002,'brow'),(.94,.85,.013,'socket'),(.91,.82,.082,'socket')]
        previous=ids
        for xs,zs,depth,material_name in layers:
            layer=(rim-center)*[xs,1,zs]+center+[0,depth,0]
            if label=='mouth' and smile:
                span=np.arange(-5,6,dtype=float)**2/25
                lift=.026*smile*np.r_[span,1.,span[::-1],1.]
                layer[:,2]+=(1-zs)*(lift-lift.mean())
            nxt=[point(x) for x in layer]
            bridge(previous,nxt,material_name)
            strips.append(nxt)
            previous=nxt
        fill(previous,'inside' if label=='mouth' else 'socket')
        if atlas:
            atlas.concentric(label,strips,len(p)-1)
        if label=='mouth':
            continue
        # Cornea is a separate patch. Use the same parameterization as the aperture.
        sign=1 if a>0 else -1
        cornea=[]
        white=[]
        center_eye=surface(7.5*sign,.41)
        longitudes=np.linspace(a,b,89)
        midline=surface(longitudes,np.full_like(longitudes,.41))
        for fraction in (.94,.8,.6,.4,.2):
            row=center_eye+(rim-center_eye)*[fraction,fraction,fraction*.912]
            t=min(1.,(.94-fraction)/.29)
            row[:,1]=(1-t)*row[:,1]+t*np.interp(row[:,0],midline[:,0],midline[:,1])+.003-(1-fraction**2)*.012
            ids_eye=[point(x) for x in row]
            white.append(ids_eye)
            if cornea:
                bridge(cornea,ids_eye,'white')
            cornea=ids_eye
        fill(cornea,'white')
        p[-1][1]=center_eye[1]-.009
        if atlas:
            atlas.concentric('white.'+label[-1],white,len(p)-1)
        # Iris disks stay inside the labelled eye, even during the close test.
        for index,(u,t,rx,rz,dep,mat) in enumerate(((7.13*sign,.412,2.28,.043,.021,'pupil'),
                                  (7.13*sign,.411,2.00,.039,.024,'iris'),
                                  (7.13*sign,.418,1.09,.027,.028,'pupil'),
                                  (7.13*sign-.91,.433,.54,.010,.032,'glint'),
                                  (7.13*sign+.82,.388,.26,.005,.030,'glint'))):
            u+=gaze*1.04
            angle=np.linspace(0,2*np.pi,28,endpoint=False)
            disk=coords(u+rx*np.cos(angle),t+rz*np.sin(angle),dep)
            center_id=point(surface(u,t,dep))
            for j in range(len(disk)):
                face([disk[j-1],disk[j],center_id],mat)
            if atlas:
                atlas.disk(int(sign<0),index,disk,center_id)
        for name,zc,zc2 in [('brow',.532,.546),('lash',.468,.483)]:
            ii=np.linspace(2.2,12.70,22)
            t=(ii-2)/11
            if name=='brow':
                lo=zc+(.019+.010*brow)*np.sin(np.pi*t)-.008*t+.025*brow*(1-t)+.005*smile
            else:
                lo=.460+.001*t
            hi=lo+(zc2-zc)*(.17+.83*np.sin(t*np.pi))
            if name=='brow':
                hi=lo+(hi-lo)*(1-.52*brow)
            edge=coords(ii*sign,lo,.011)
            other=coords(ii*sign,hi,.011)
            if name=='lash':
                for j,k in enumerate(other):
                    p[k][2]+=.009*blink*(.2+.8*np.sin(np.pi*t[j]))
            for j in range(len(ii)-1):
                quad=[edge[j],edge[j+1],other[j+1],other[j]]
                face(quad if sign==1 else quad[::-1],'brow')
            if atlas:
                atlas.strip(int(sign<0),name,edge,other)
            line(label+'.'+name,edge,'inner to outer')
    out=(np.asarray(p)*head_size)+base
    out[ring]=neck_ring
    if atlas:
        uv_out.append(atlas.finish())
    return out,f,material,lines,top
