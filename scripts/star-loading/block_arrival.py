"""Stage A-C blocking only: arrival, throw, first thumb acquisition.

The corrected star and joint-review checkpoint remain separate. These golden
poses must be inspected before splining or adding the ring/index acquisitions.
"""
import bpy, math, sys, json
from mathutils import Quaternion,Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import anatomy_route

POSES=[
 {'t':0,'R':((-.05,0,-.25),0,8,[.5,.9,.6,.7,.9]),'L':((.15,-.075,-.28),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':.6,'R':((-.05,0,-.01),0,8,[.5,.9,.6,.7,.9]),'L':((.15,-.075,-.06),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':.75,'R':((-.05,0,-.01),-8,6,[.12,.25,.35,.4,.6]),'L':((.14,-.07,-.06),0,18,[.06,.08,.8,1.05,1.1])},
 {'t':1.15,'R':((-.055,0,-.02),-15,5,[.1,.25,.35,.4,.6]),'L':((.1,-.035,-.08),0,18,[.03,.08,.8,1.05,1.1])},
 {'t':1.4,'R':((-.055,0,-.02),-20,5,[.1,.25,.35,.4,.6]),'L':((.075,-.06,-.08),0,18,[.02,.08,.8,1.05,1.1])},
 {'t':1.75,'R':((-.055,0,-.02),-18,6,[.1,.25,.35,.4,.6]),'L':((.14,-.075,-.055),0,18,[.16,.08,.8,1.05,1.1])},
 {'t':2.0,'fitRing':True,'R':((-.055,0,-.025),-14,8,[.4,.4,.433794873,.539678894,.8]),'L':((.14,-.075,-.055),0,18,[.16,.08,.8,1.05,1.1])},
 {'t':2.25,'R':((-.01,0,-.025),10,12,[.12,.65,.55,.55,.95]),'L':((.12,-.085,-.05),0,18,[.16,.08,.8,1.05,1.1])},
 {'t':2.65,'acquire':'B','leftRoll':-70,'rightRoll':15,'indexFraction':.95,'offset':(.04,0,-.012),'thumbTuck':True,'R':((.02,0,0),28,18,[.7,1.3,1.05,.18,1.1]),'L':((.1,-.075,-.055),90,18,[.16,.08,.8,1.05,1.1])},
 {'t':2.95,'R':((.02,0,0),28,18,[.12,.9,1.05,.25,1.1]),'L':((.14,-.075,-.045),0,18,[.16,.08,.8,1.05,1.1])},
 {'t':3.3,'R':((-.085,-.015,-.08),-15,8,[.12,.9,.6,.3,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':3.6,'correctedThumb':True,'R':((.02,0,0),28,18,[.12,1.1,1.15,.18,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':3.85,'correctedThumb':True,'R':((.02,0,0),28,18,[.12,1.1,1.05,.18,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':4.1,'correctedThumb':True,'R':((.02,0,0),28,18,[.12,1.1,1.05,.18,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':4.65,'correctedThumb':True,'axle':(-.051,-.064,-.079),'R':((.02,0,0),28.3,17.7,[.12,1.1,1.05,.18,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':4.75,'correctedThumb':True,'axle':(-.07,-.10,-.085),'R':((.015,0,-.005),27,17,[.12,1.3,1.15,.18,1.1]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':4.94,'axle':(-.105,-.13,-.085),'R':((.005,0,-.01),26,16,[.08,1.3,1.15,.18,1.]),'L':((.14,-.075,-.045),0,18,[.1,.08,.8,1.05,1.1])},
 {'t':5.12,'thumbTuck':True,'axle':(-.08,-.14,-.08),'R':((-.01,0,-.02),25,16,[.7,1.3,1.15,.18,.9]),'L':((.16,-.075,-.045),0,16,[.1,.45,.8,1.05,1.1])},
 {'t':5.30,'thumbTuck':True,'axle':(-.015,-.14,-.065),'R':((-.025,0,-.03),25,16,[.7,1.3,1.15,.65,.9]),'L':((.18,-.075,-.055),4,15,[.1,.45,.8,1.05,1.1])},
 {'t':5.48,'thumbTuck':True,'axle':(.06,-.12,-.035),'R':((-.045,0,-.055),22,15,[.7,1.3,1.15,.8,.9]),'L':((.20,-.075,-.085),7,12,[.55,.5,.8,1.05,1.1])},
 {'t':5.80,'thumbTuck':True,'axle':(.10,-.10,.015),'R':((-.10,0,-.14),18,12,[.7,1.3,.25,.8,.9]),'L':((.24,-.075,-.19),10,10,[.45,.5,.8,1.05,1.1])},
 {'t':6.10,'thumbTuck':True,'axle':(.055,-.10,.04),'R':((-.16,0,-.28),15,10,[.7,1.3,.12,.8,.9]),'L':((.25,-.075,-.30),10,10,[.4,.5,.8,1.05,1.1])}
]

def apply_hand(side, values):
    wrist,arm_angle,wrist_angle,curls=values
    rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
    for b in rig.pose.bones:b.matrix_basis.identity();b.rotation_mode='QUATERNION'
    rig.pose.bones['Forearm.'+side].rotation_quaternion=Quaternion((0,0,1),math.radians(arm_angle))
    rig.pose.bones['Wrist.'+side].rotation_quaternion=Quaternion((0,0,1),math.radians(wrist_angle))
    for finger,curl in zip(['Thumb','Index','Middle','Ring','Pinky'],curls):
        for part,factor in [('Proximal',1),('Middle',.85),('Distal',.55),('MCP_Volume',.5),('PIP_Volume',.7),('DIP_Volume',.7),('IP_Volume',.7)]:
            b=rig.pose.bones.get(f'{finger}_{part}.{side}')
            if b:b.rotation_quaternion=Quaternion((1,0,0),curl*factor)
        if side=='R':
            # The supplied articulation clip drives each volume helper at
            # half of its corresponding joint, not half of another joint.
            for helper,part in [('MCP_Volume','Proximal'),('PIP_Volume','Middle'),('DIP_Volume','Distal'),('IP_Volume','Distal')]:
                h=rig.pose.bones.get(f'{finger}_{helper}.{side}');joint=rig.pose.bones.get(f'{finger}_{part}.{side}')
                if h and joint:h.rotation_quaternion=Quaternion((1,0,0),0).slerp(joint.rotation_quaternion,.5)
    if side=='R':
        rig.pose.bones['Thumb_Metacarpal.R'].rotation_quaternion=Quaternion((0,1,0),math.radians(6))@Quaternion((1,0,0),math.radians(4))
    bpy.context.view_layer.update()
    rig.location+=Vector(wrist)-(rig.matrix_world@rig.pose.bones['Wrist.'+side].head)
    bpy.context.view_layer.update()

def contact(side,finger,part,fraction,radius):
    rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
    b=rig.pose.bones[f'{finger}_{part}.{side}']
    center=rig.matrix_world@b.head.lerp(b.tail,fraction)
    axis=(rig.matrix_world.to_3x3()@(b.tail-b.head)).normalized()
    front=Vector((0,-1,0));front=(front-axis*front.dot(axis)).normalized()
    across=axis.cross(front).normalized()
    return center,front,across,radius

def collar(c,angle):
    center,front,across,radius=c
    return center+(front*math.cos(angle)+across*math.sin(angle))*radius

def all_contacts():
    return {'P':contact('R','Middle','Middle',.95,.0075),
            'C':contact('L','Thumb','Distal',.64,.0065),
            'E':contact('R','Ring','Distal',.64,.0065),
            'B':contact('L','Index','Distal',.64,.0065),
            'A':contact('R','Thumb','Distal',.64,.0065),
            'D':contact('R','Middle','Distal',.55,.0065)}

def acquire(name,fraction=.55):
    contacts=all_contacts()
    p,e=collar(contacts['P'],0),collar(contacts['E'],0)
    left=bpy.data.objects['ARM_Left_Hand']
    if name=='E':left.location+=(p+2*(e-p))-collar(contacts['C'],0)
    if name=='B':
        # Acquire the actual existing P-E free span, using the outside of the
        # skin/nail surface rather than an estimated bone-centre offset.
        old,_=anatomy_route.refresh(route=['P','E','C'],write=False)
        surface,_=anatomy_route.refresh(route=['B'],touch=index_touch(),write=False)
        left.location+=old[40].lerp(old[41],fraction)-surface[0]
    bpy.context.view_layer.update()

def index_touch():
    old,contacts=anatomy_route.refresh(route=['P','E','C'],write=False)
    center,front,across,side,finger=contacts['B']
    axis=front.cross(across).normalized()
    direction=(old[41]-old[40]).normalized()
    normal=axis.cross(direction).normalized()
    # Approach from in front of the existing cord: the back of the index
    # contacts it, leaving the finger volume outside the throwing hand.
    if normal.dot(front)>0:normal.negate()
    return {'name':'B','angle':math.atan2(normal.dot(across),normal.dot(front))}

def fit_ring():
    with open(ROOT+'/qa/star-loading/ring-contact-fit.json') as f:fit=json.load(f)
    x=fit['parameters'];rig=bpy.data.objects['ARM_Right_Hand']
    wrist=rig.matrix_world@rig.pose.bones['Wrist.R'].head
    rig.pose.bones['Forearm.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(-14))@Quaternion((0,1,0),x[4])
    rig.pose.bones['Ring_Metacarpal.R'].rotation_quaternion=Quaternion((0,0,1),x[2])
    rig.pose.bones['Middle_Metacarpal.R'].rotation_quaternion=Quaternion((0,0,1),x[3])
    bpy.context.view_layer.update()
    rig.location+=wrist-(rig.matrix_world@rig.pose.bones['Wrist.R'].head)
    bpy.context.view_layer.update()

def roll_left(angle,arm_angle):
    rig=bpy.data.objects['ARM_Left_Hand']
    wrist=rig.matrix_world@rig.pose.bones['Wrist.L'].head
    rig.pose.bones['Forearm.L'].rotation_quaternion=Quaternion((0,0,1),math.radians(arm_angle))@Quaternion((0,1,0),math.radians(angle))
    bpy.context.view_layer.update()
    rig.location+=wrist-(rig.matrix_world@rig.pose.bones['Wrist.L'].head)
    bpy.context.view_layer.update()

def roll_right(angle,arm_angle):
    rig=bpy.data.objects['ARM_Right_Hand']
    wrist=rig.matrix_world@rig.pose.bones['Wrist.R'].head
    rig.pose.bones['Forearm.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(arm_angle))@Quaternion((0,1,0),math.radians(angle))
    bpy.context.view_layer.update()
    rig.location+=wrist-(rig.matrix_world@rig.pose.bones['Wrist.R'].head)
    bpy.context.view_layer.update()

def corrected_thumb():
    rig=bpy.data.objects['ARM_Right_Hand']
    for name,angle in [('Thumb_Proximal.R',10),('Thumb_Distal.R',7),('Thumb_MCP_Volume.R',5),('Thumb_IP_Volume.R',3.5)]:
        rig.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),math.radians(angle))
    bpy.context.view_layer.update()

def tuck_thumb():
    rig=bpy.data.objects['ARM_Right_Hand']
    rig.pose.bones['Thumb_Metacarpal.R'].rotation_quaternion=Quaternion((0,1,0),math.radians(20))@Quaternion((1,0,0),math.radians(20))
    for name,angle in [('Thumb_Proximal.R',45),('Thumb_Distal.R',20),('Thumb_MCP_Volume.R',22.5),('Thumb_IP_Volume.R',10)]:
        rig.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),math.radians(angle))
    bpy.context.view_layer.update()

def offset_pair(value):
    for name in ['ARM_Right_Hand','ARM_Left_Hand']:bpy.data.objects[name].location+=Vector(value)
    bpy.context.view_layer.update()

def route_pose(time,catch_target):
    p=contact('R','Middle','Middle',.95,.0075)
    c=contact('L','Thumb','Distal',.64,.0065)
    p_exit=collar(p,0);c_touch=collar(c,0)
    if time<=.6:
        axle=p_exit+Vector((.008,-.018,-.025))
    elif time<=1.4:
        u=max(0,min(1,(time-.6)/.8))
        grip=p_exit+Vector((.008,-.018,-.025))
        axle=grip.lerp(catch_target,u*u)
    elif time<3.3:
        axle=c_touch+Vector((.012,-.006,-.09))
    else:
        contacts=all_contacts();a=collar(contacts['A'],0);d=collar(contacts['D'],0)
        if time==3.3:axle=c_touch+2.5*(a-c_touch)
        elif time<3.85:axle=a+Vector((-.015,-.01,-.14))
        elif time==3.85:axle=a+4*(d-a)
        else:axle=Vector((-.052917212,-.065004461,-.080637641))
    authored=next((pose.get('axle') for pose in POSES if abs(pose['t']-time)<1e-7),None)
    if authored is not None:axle=Vector(authored)
    root=bpy.data.objects['RY8_Root'];anchor=bpy.data.objects['RY8_String_Axle_Anchor']
    bpy.context.view_layer.update();root.location+=axle-anchor.matrix_world.translation
    bpy.context.view_layer.update()
    route=['P']
    touch=None
    for name,activation in [('B',2.65),('E',2.0),('C',1.4),('A',3.3),('D',3.85)]:
        if time<activation:continue
        from contact_schedule import RELEASE
        if name in RELEASE and time>=RELEASE[name][2]:continue
        route.append(name)
        if time==activation:touch=index_touch() if name=='B' else name
    points,_=anatomy_route.refresh(axle,route,touch)
    length=sum((b-a).length for a,b in zip(points,points[1:]))
    # Blender imports this cylinder along Y; the original glTF runtime uses Z.
    # Its measured axle diameter is 7.8 mm, so radius is 3.9 mm.
    bpy.data.objects['RY8_Body_Spin'].rotation_euler.y=-max(0,length-.07)/.0039
    return {'time':time,'axle':list(axle),'visibleLength':length,'route':route+['axle']}

def build(render=True):
    scene=bpy.context.scene;scene.render.fps=60
    actions={side:bpy.data.actions.get('Star_Loading_'+side) for side in ['R','L']}
    for side in ['R','L']:
        rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
        rig.animation_data.action=None
    # Rebuilding this authored derivative must not retain abandoned breakdowns.
    # The four original source clips and the anatomy review action stay intact.
    for action in actions.values():
        if not action:continue
        for layer in action.layers:
            for strip in layer.strips:
                for channelbag in strip.channelbags:
                    for curve in channelbag.fcurves:curve.keyframe_points.clear()
    # At acquisition the new contact lies on the previous free span, rather
    # than the cord jumping to an unrelated point.
    catch=next(p for p in POSES if p['t']==1.4)
    for side in ['R','L']:apply_hand(side,catch[side])
    p=collar(contact('R','Middle','Middle',.95,.0075),0)
    c=collar(contact('L','Thumb','Distal',.64,.0065),0)
    target=p+1.65*(c-p)
    reports=[]
    for pose in POSES:
        for side in ['R','L']:
            bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'].animation_data.action=None
        frame=round(pose['t']*60)+1;scene.frame_set(frame)
        for side in ['R','L']:apply_hand(side,pose[side])
        if pose.get('fitRing'):fit_ring()
        if pose.get('leftRoll'):roll_left(pose['leftRoll'],pose['L'][1])
        if pose.get('rightRoll'):roll_right(pose['rightRoll'],pose['R'][1])
        if pose.get('correctedThumb'):corrected_thumb()
        if pose.get('thumbTuck'):tuck_thumb()
        if pose.get('acquire'):acquire(pose['acquire'],pose.get('indexFraction',.55))
        if pose.get('offset'):offset_pair(pose['offset'])
        for side in ['R','L']:
            rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
            if actions[side]:
                rig.animation_data.action=actions[side]
                rig.animation_data.action_slot=next(s for s in actions[side].slots if s.name_display==rig.name)
            rig.keyframe_insert('location',frame=frame)
            for bone in rig.pose.bones:bone.keyframe_insert('rotation_quaternion',frame=frame,group=bone.name)
            actions[side]=rig.animation_data.action
        reports.append(route_pose(pose['t'],target))
        if render and pose['t']>=.6:
            scene.render.resolution_x=1000;scene.render.resolution_y=625;scene.cycles.samples=16
            scene.camera=bpy.data.objects['Star_Validation_Camera']
            scene.render.filepath=ROOT+f'/qa/star-loading/arrival-block-{frame:03d}.png'
            bpy.ops.render.render(write_still=True)
    for side in ['R','L']:
        rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
        action=rig.animation_data.action;action.name='Star_Loading_'+side;action.use_fake_user=True
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for key in fc.keyframe_points:key.interpolation='CONSTANT'
    with open(ROOT+'/qa/star-loading/arrival-block.json','w') as f:json.dump({'stage':'golden-pose blocking, not final animation','poses':reports,'catchTarget':list(target)},f,indent=2)
    print(json.dumps({'goldenPoses':len(reports),'lastTime':reports[-1]['time'],'maxVisibleLength':max(r['visibleLength'] for r in reports)}))
