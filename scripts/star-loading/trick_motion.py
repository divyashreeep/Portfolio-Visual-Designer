"""One authored playhead for skeletal poses, routed cord and yo-yo anchor.

Development preview only. The approved website remains untouched.
"""
import bpy, math, json, sys, bisect
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import anatomy_route, block_arrival
from contact_schedule import ACQUIRE as EVENTS,RELEASE,ORDER
with open(ROOT+'/qa/star-loading/arrival-block.json') as f:ROWS=json.load(f)['poses']
TIMES=[r['time'] for r in ROWS]
POSITIONS=[Vector(r['axle']) for r in ROWS]
# Carry the outgoing free span below/in front of the palm during pullback.
# This is an authored swing breakdown, not a straight shortcut through it.
index=bisect.bisect_left(TIMES,3.45)
TIMES.insert(index,3.45);POSITIONS.insert(index,Vector((-.11,-.12,-.085)))
index=bisect.bisect_left(TIMES,3.37)
TIMES.insert(index,3.37);POSITIONS.insert(index,Vector((-.18,-.13,-.085)))
index=bisect.bisect_left(TIMES,3.335)
TIMES.insert(index,3.335);POSITIONS.insert(index,Vector((-.17,-.13,-.09)))
NORMALS={}
SLIPS={}

def throwing_loop(t):
    rig=bpy.data.objects['ARM_Right_Hand']
    middle=rig.pose.bones['Middle_Middle.R'];distal=rig.pose.bones['Middle_Distal.R']
    u=max(0,min(1,(t-5.64)/.20));q=1-u
    center=middle.head.lerp(middle.tail,.95)*q**3+middle.tail*(3*q*q*u)+distal.head*(3*q*u*u)+distal.head.lerp(distal.tail,1.08)*u**3
    axis=(middle.tail-middle.head).normalized().lerp((distal.tail-distal.head).normalized(),u*u*(3-2*u)).normalized()
    return rig.matrix_world@center,(rig.matrix_world.to_3x3()@axis).normalized()

def seek(t):
    value=t*60+1;integer=math.floor(value+1e-7)
    bpy.context.scene.frame_set(integer,subframe=max(0,value-integer))
    bpy.context.view_layer.update()

def bone_matrix(name):
    definition=next(d for d in anatomy_route.DEFINITIONS if d[0]==name)
    _,side,finger,part,fraction=definition
    rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
    return rig.matrix_world@rig.pose.bones[f'{finger}_{part}.{side}'].matrix

def calibrate():
    saved=bpy.context.scene.frame_current_final
    for name,time in EVENTS.items():
        seek(time)
        _,contacts=anatomy_route.refresh(route=[name],touch=name,write=False)
        center,front,across,side,finger=contacts[name]
        angle=block_arrival.index_touch()['angle'] if name=='B' else 0
        normal=front*math.cos(angle)+across*math.sin(angle)
        NORMALS[name]=bone_matrix(name).to_3x3().inverted()@normal
    for name,(_,slip,_) in RELEASE.items():
        seek(slip)
        _,contacts=anatomy_route.refresh(route=[name],touch=name,fractions={name:1.08},write=False)
        center,front,across,side,finger=contacts[name]
        normal=bone_matrix(name).to_3x3()@NORMALS[name]
        SLIPS[name]={'center':center.copy(),'front':front.copy(),'across':across.copy(),'normal':normal.copy(),'radius':.0059}
        captured=evaluate(slip-1e-6)
        SLIPS[name]['points']=captured['sections'][name]
        SLIPS[name]['sourceCenter']=center.copy()
    seek(5.84)
    center,axis=throwing_loop(5.84);front=Vector((0,-1,0));front=(front-axis*front.dot(axis)).normalized()
    SLIPS['P']={'center':center.copy(),'front':front,'across':axis.cross(front).normalized(),'radius':.0059}
    points,_=anatomy_route.refresh(axle=anchor(5.84),route=['P'],write=False,contact_positions={'P':(center,axis)})
    SLIPS['P']['points']=points[:-1];SLIPS['P']['sourceCenter']=center.copy()
    seek((saved-1)/60)
    print('Calibrated bone-local contact normals',list(NORMALS))

def slope(index,axis):
    if index==0:return 0.
    if index==len(TIMES)-1:return (POSITIONS[-1][axis]-POSITIONS[-2][axis])/(TIMES[-1]-TIMES[-2])
    hp=TIMES[index]-TIMES[index-1];hn=TIMES[index+1]-TIMES[index]
    dp=(POSITIONS[index][axis]-POSITIONS[index-1][axis])/hp
    dn=(POSITIONS[index+1][axis]-POSITIONS[index][axis])/hn
    if dp*dn<=0:return 0.
    w1=2*hn+hp;w2=hn+2*hp
    return (w1+w2)/(w1/dp+w2/dn)

def anchor(t):
    i=max(0,min(len(TIMES)-2,bisect.bisect_right(TIMES,t)-1))
    h=TIMES[i+1]-TIMES[i];u=max(0,min(1,(t-TIMES[i])/h))
    return Vector([(2*u**3-3*u*u+1)*POSITIONS[i][a]+(u**3-2*u*u+u)*h*slope(i,a)
                   +(-2*u**3+3*u*u)*POSITIONS[i+1][a]+(u**3-u*u)*h*slope(i+1,a) for a in range(3)])

def evaluate(t,fractions=None,offsets=None):
    if not NORMALS:calibrate()
    seek(t)
    if offsets:
        for side,value in offsets.items():
            bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'].location+=Vector(value)
        bpy.context.view_layer.update()
    route=[n for n in ORDER if n=='P' or (t>=EVENTS[n]-1e-8 and (n not in RELEASE or t<RELEASE[n][2]))]
    wraps={}
    for n in route:
        if n=='P':continue
        duration={'C':.10,'E':.08,'B':.16,'A':.10,'D':.08}[n]
        u=max(0,min(1,(t-EVENTS[n])/duration));u=u*u*(3-2*u)
        normal=bone_matrix(n).to_3x3()@NORMALS[n]
        wraps[n]={'worldNormal':list(normal),'blend':u}
        if n=='C':
            tangent=max(0,min(1,(t-5.30)/.10));wraps[n]['outgoingTangentBlend']=tangent*tangent*(3-2*tangent)
    axle=anchor(t)
    if fractions is None:
        # The ring loop rolls towards the joint during pronation, then settles
        # distally as the finger opens. The route stays on the same finger.
        slide=[(2.,.64),(2.10,.30),(2.16,.30),(2.25,.64)]
        fraction=.64
        for (ta,fa),(tb,fb) in zip(slide,slide[1:]):
            if ta<=t<=tb:
                u=(t-ta)/(tb-ta);u=u*u*(3-2*u);fraction=fa+(fb-fa)*u;break
        fractions={'E':fraction}
    free={}
    for name,(start,slip,end) in RELEASE.items():
        if name not in route or t<start:continue
        base=next(d[4] for d in anatomy_route.DEFINITIONS if d[0]==name)
        u=max(0,min(1,(t-start)/(slip-start)));u=u*u*(3-2*u)
        fractions[name]=base+(1.08-base)*u
        if t<slip:continue
        s=max(0,min(1,(t-slip)/(end-slip)));blend=s*s*(3-2*s)
        reduced=[n for n in route if n!=name];sections={}
        anatomy_route.refresh(axle,reduced,write=False,wraps=wraps,fractions=fractions,sections_out=sections)
        index=route.index(name)
        before=sections[route[index-1]][-1]
        after=sections[route[index+1]][0] if index+1<len(route) else axle
        v=after-before;p=SLIPS[name]['center']
        factor=max(0,min(1,(p-before).dot(v)/max(v.length_squared,1e-12)))
        target=before+v*factor
        clearance=Vector((-.010,-.014,.006)) if name=='E' else Vector((0,-.006,-.002))
        center=p.lerp(target,blend)+clearance*math.sin(math.pi*s)
        free[name]={**SLIPS[name],'center':center,'blend':blend}
        wraps[name]['worldNormal']=list(SLIPS[name]['normal'])
    contact_positions={'P':throwing_loop(t)} if t>=5.64 else None
    if t>=5.84:
        u=max(0,min(1,(t-5.84)/.16));u=u*u*(3-2*u)
        # The throwing loop slips off before the hand exits. Its now-free end
        # continues with the outgoing momentum while the small loop opens.
        free['P']={**SLIPS['P'],'center':SLIPS['P']['center']+Vector((-.045,-.012,-.06))*u,'blend':u}
    sections={}
    exit_angles=None
    if 5.27<t<5.39:
        u=(t-5.27)/.12;u=u*u*(3-2*u);exit_angles={'P':1.25*(1-2*u)}
    points,contacts=anatomy_route.refresh(axle,route,wraps=wraps,fractions=fractions,free=free,sections_out=sections,contact_positions=contact_positions,exit_angles=exit_angles)
    length=sum((b-a).length for a,b in zip(points,points[1:]))
    spin=bpy.data.objects['RY8_Body_Spin'];spin.rotation_euler.y=-max(0,length-.07)/.0039-12*max(0,t-.75)
    bpy.context.view_layer.update()
    root=bpy.data.objects['RY8_Root'];attachment=bpy.data.objects['RY8_String_Axle_Anchor']
    root.location+=axle-attachment.matrix_world.translation
    bpy.context.view_layer.update()
    return {'time':t,'route':route+['axle'],'visibleLength':length,'woundReserve':1.-length,'spin':spin.rotation_euler.y,
            'points':points,'sections':sections,'free':list(free),'axle':list(axle)}

def render_batch(start,end):
    import os
    scene=bpy.context.scene;scene.camera=bpy.data.objects['Star_Validation_Camera']
    scene.render.resolution_x=800;scene.render.resolution_y=500;scene.cycles.samples=12
    out=ROOT+'/qa/star-loading/trick-preview-frames';os.makedirs(out,exist_ok=True)
    rows=[]
    for index in range(start,end+1):
        t=min(TIMES[-1],index/15);data=evaluate(t)
        scene.render.filepath=out+f'/frame{index:04d}.png';bpy.ops.render.render(write_still=True)
        rows.append({k:v for k,v in data.items() if k not in ['points','sections']})
    with open(ROOT+f'/qa/star-loading/trick-preview-{start}-{end}.json','w') as f:json.dump(rows,f,indent=2)
    print('Rendered motion samples',start,end)
