"""Small FK fit for a ring catch without stacking the palms.

Uses the supplied bone rest matrices. No mesh changes or new dependencies.
Fits ring flexion, neighbouring finger spread and forearm pronation inside
bounded authoring ranges; these are not claimed as medical joint limits.
"""
import bpy, math, json, numpy as np
from mathutils import Quaternion,Vector,Matrix
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
r=bpy.data.objects['ARM_Right_Hand']
rest={b.name:b.matrix_local.copy() for b in r.data.bones}
relative={b.name:(b.parent.matrix_local.inverted()@b.matrix_local if b.parent else b.matrix_local.copy()) for b in r.data.bones}
parents={b.name:b.parent.name if b.parent else None for b in r.data.bones}
length={b.name:b.length for b in r.data.bones}
rotation=r.matrix_world.to_3x3().normalized().to_4x4()
target_wrist=Vector((-.055,0,-.025))
C=Vector((.07032555,-.12873438,.01482178))

def evaluate(x):
    ring,middle,ring_spread,middle_spread,roll,fraction=x
    q={'Forearm.R':Quaternion((0,0,1),math.radians(-14))@Quaternion((0,1,0),roll),
       'Wrist.R':Quaternion((0,0,1),math.radians(8)),
       'Ring_Metacarpal.R':Quaternion((0,0,1),ring_spread),
       'Middle_Metacarpal.R':Quaternion((0,0,1),middle_spread)}
    for finger,curl in [('Ring',ring),('Middle',middle)]:
        for part,factor in [('Proximal',1),('Middle',.85),('Distal',.55)]:q[f'{finger}_{part}.R']=Quaternion((1,0,0),curl*factor)
    cache={}
    def pose(name):
        if name not in cache:
            basis=q.get(name,Quaternion((1,0,0),0)).to_matrix().to_4x4()
            cache[name]=(pose(parents[name]) if parents[name] else Matrix.Identity(4))@relative[name]@basis
        return cache[name]
    translation=target_wrist-(rotation@pose('Wrist.R')).translation
    def contact(name,fraction,radius):
        matrix=rotation@pose(name)
        center=matrix@Vector((0,length[name]*fraction,0))+translation
        axis=matrix.to_3x3().col[1].normalized()
        front=Vector((0,-1,0));front=(front-axis*front.dot(axis)).normalized()
        return center+front*radius
    P=contact('Middle_Middle.R',.95,.0075)
    E=contact('Ring_Distal.R',.64,.0065)
    return P,E,E-P.lerp(C,fraction)

lo=np.array([.2,.2,-math.radians(18),-math.radians(15),-math.radians(35),.06])
hi=np.array([1.05,.85,math.radians(18),math.radians(15),math.radians(35),.45])
seed=np.array([.55,.35,-.2,.15,0,.15])
rng=np.random.default_rng(154)
best=None
for attempt in range(16):
    x=seed.copy() if attempt==0 else rng.uniform(lo,hi)
    def residual(v):
        delta=np.array(evaluate(v)[2])
        return np.r_[delta,(v-seed)/(hi-lo)*.00012]
    for it in range(70):
        y=residual(x);J=np.empty((len(y),len(x)))
        for k in range(len(x)):
            v=x.copy();v[k]+=.0003;J[:,k]=(residual(v)-y)/.0003
        step=np.linalg.solve(J.T@J+np.eye(6)*.000001,-J.T@y)
        step=np.clip(step,-.12,.12)
        improved=False
        for rate in [1,.5,.2,.05]:
            v=np.clip(x+step*rate,lo,hi)
            if np.linalg.norm(residual(v))<np.linalg.norm(y):x=v;improved=True;break
        if not improved:break
    error=float(np.linalg.norm(np.array(evaluate(x)[2])))
    if best is None or error<best['distanceMetres']:
        p,e,d=evaluate(x)
        best={'parameters':list(x),'distanceMetres':error,'P':list(p),'E':list(e),'C':list(C),'degrees':{'ringSpread':math.degrees(x[2]),'middleSpread':math.degrees(x[3]),'forearmRoll':math.degrees(x[4])}}
with open(ROOT+'/qa/star-loading/ring-contact-fit.json','w') as f:json.dump(best,f,indent=2)
print(json.dumps(best))
