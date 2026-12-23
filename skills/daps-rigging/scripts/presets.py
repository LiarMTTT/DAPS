"""DAPS armature profiles. Read-only profile inspection does not require Blender."""
from __future__ import annotations
import argparse
import json
import re

LABELS={'animation':'DAPS Animation','ue':'UE5 · IK Rig','vrc':'VRC · Unity Humanoid'}
TORSO=('root','hips','spine','chest','neck','head')
LIMB=('clavicle','upper_arm','forearm','hand','thigh','shin','foot','toe')
FINGERS=('thumb','index','middle','ring','little')
SIDES=('.L','.R')
EXTRA=('hair','hair_end','elbow_roll','sleeve_fold','sleeve_hem','skirt','train')
CORE=TORSO+tuple(k+s for s in SIDES for k in LIMB)
DIGITS=tuple(k+str(j)+s for s in SIDES for k in FINGERS for j in (1,2,3))
UE_TORSO=('root','pelvis','spine_01','spine_02','neck_01','head')
UE_LIMB=('clavicle','upperarm','lowerarm','hand','thigh','calf','foot','ball')
VR_TORSO=('Root','Hips','Spine','Chest','Neck','Head')
VR_LIMB=('Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes')
UE_GUIDES={'ik_foot_root':('root',None),'ik_foot_l':('ik_foot_root','foot.L'),
           'ik_foot_r':('ik_foot_root','foot.R'),'ik_hand_root':('root',None),
           'ik_hand_gun':('ik_hand_root','hand.R'),'ik_hand_l':('ik_hand_gun','hand.L'),
           'ik_hand_r':('ik_hand_gun','hand.R')}


def need(ok,why):
    if not ok:raise ValueError(why)


def chains():
    return [dict(upper=a+s,lower=b+s,tip=c+s,goal='IK_'+c+s,pole='Pole_'+pole+s)
            for s in SIDES for a,b,c,pole in (
                ('upper_arm','forearm','hand','elbow'),('thigh','shin','foot','knee'))]


def label(profile,key):
    need(profile in LABELS,'unknown skeleton profile')
    if profile=='animation':return key
    ue=profile=='ue'
    if key in TORSO:return (UE_TORSO if ue else VR_TORSO)[TORSO.index(key)]
    side=key[-2:] if key[-2:] in SIDES else ''
    k=key[:-2] if side else key
    suffix={'':'','.L':'_l','.R':'_r'}[side]
    leftright={'':'','.L':'Left','.R':'Right'}[side]
    finger=re.fullmatch(r'(thumb|index|middle|ring|little)([123])',k)
    if k in LIMB and side:
        i=LIMB.index(k)
        return UE_LIMB[i]+suffix if ue else leftright+VR_LIMB[i]
    if finger and side:
        group,j=finger.groups()
        if ue:return ('pinky' if group=='little' else group)+'_0'+j+suffix
        return leftright+group.title()+('Proximal','Intermediate','Distal')[int(j)-1]
    need(re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_]*',k) is not None,'unmapped extension: '+key)
    return 'aux_'+k+suffix if ue else 'ZZ_Aux_'+leftright+''.join(t.title() for t in k.split('_'))


def project(profile,names,parents):
    """Project an explicit DAPS-compatible control map onto an export skeleton. Never match by proximity."""
    need(profile in LABELS,'unknown skeleton profile')
    names=list(names)
    need(set(names)==set(parents) and len(names)==len(set(names)), 'incomplete bone identity')
    need(set(CORE)<=set(names),'missing necessary body roles')
    need(parents['root'] is None and all(parents[k] in names for k in names if k!='root'),'single root required')
    for k in names:
        trail=set()
        while k is not None:
            need(k not in trail,'parent cycle')
            trail.add(k);k=parents[k]
    for a,b in zip(TORSO,TORSO[1:]):
        need(parents[b]==a,'unexpected spine parent: '+b)
    def check(items):
        for a,b in zip(items,items[1:]):need(parents[b]==a,'wrong limb parent: '+b)
    for s in SIDES:
        check(['chest']+[v+s for v in LIMB[:4]])
        check(['hips']+[v+s for v in LIMB[4:]])
        for finger in FINGERS:
            blocks=[finger+str(i)+s for i in (1,2,3)]
            if set(blocks)&set(names):
                need(set(blocks)<=set(names),'partial finger chain')
                check(['hand'+s]+blocks)
    mapping={k:label(profile,k) for k in names}
    guides=UE_GUIDES if profile=='ue' else {}
    allnames=list(mapping.values())+list(guides)
    need(len(set(n.casefold() for n in allnames))==len(allnames) and
         all(0<len(k.encode('utf8'))<=60 and '\0' not in k for k in allnames),'nonunique or invalid output name')
    body={label('vrc',k):mapping[k] for k in (*CORE,*DIGITS) if k in mapping and k!='root'}
    paths={'Spine':('spine','chest'),'Head':('neck','head')}
    for s in SIDES:
        prefix='Left' if s=='.L' else 'Right'
        for group,a,b in [('Clavicle','clavicle','clavicle'),('Arm','upper_arm','hand'),('Leg','thigh','toe')]:
            paths[prefix+group]=(a+s,b+s)
        for finger in FINGERS:
            if finger+'1'+s in mapping:
                paths[prefix+finger.title()]=(finger+'1'+s,finger+'3'+s)
    return dict(schema='daps.skeleton-profile.1',profile=profile,label=LABELS[profile],
                bones=mapping,parents={v:mapping.get(parents[k]) for k,v in mapping.items()},
                retarget_root=mapping['hips'],root=mapping['root'],
                chains={key:[mapping[a],mapping[b]] for key,(a,b) in paths.items()},
                humanoid=body if profile=='vrc' else {},
                guides={k:{'parent':link,'follow':mapping.get(target)} for k,(link,target) in guides.items()},
                controls=chains(),signoff=None)


def canonical():
    p={'root':None,'hair':'head','hair_end':'hair'}
    for a,b in zip(TORSO,TORSO[1:]):p[b]=a
    for s in SIDES:
        for seq in [['chest']+[k+s for k in LIMB[:4]],['hips']+[k+s for k in LIMB[4:]]]:
            for a,b in zip(seq,seq[1:]):p[b]=a
        for g in FINGERS:
            for i in range(1,4):p[g+str(i)+s]='hand'+s if i==1 else g+str(i-1)+s
        p.update({a+s:b for a,b in [('skirt','hips'),('train','hips'),('elbow_roll','upper_arm'+s),
                 ('sleeve_fold','forearm'+s),('sleeve_hem','sleeve_fold'+s)]})
    return p


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile',choices=['list',*LABELS])
    choice=parser.parse_args().profile
    parents=canonical()
    print(json.dumps(LABELS if choice=='list' else project(choice,list(parents),parents),ensure_ascii=False,indent=2))
