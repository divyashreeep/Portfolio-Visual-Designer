"""Right-hand-only anatomical pose correction; no choreography advancement."""
import bpy, math, json, hashlib
from mathutils import Quaternion, Vector

ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
scene=bpy.data.scenes['Star_Loading_Working']
bpy.context.window.scene=scene
right=bpy.data.objects['ARM_Right_Hand']
left=bpy.data.objects['ARM_Left_Hand']

def fingerprint(rig):
    bpy.context.view_layer.update()
    data={'object':[list(row) for row in rig.matrix_world],
          'pose':{b.name:[list(row) for row in b.matrix_basis] for b in rig.pose.bones},
          'action':rig.animation_data.action.name if rig.animation_data.action else None,
          'nla':[(t.name,t.mute) for t in rig.animation_data.nla_tracks]}
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

left_before=fingerprint(left)
axle=Vector(bpy.data.curves['Star_Static_Route'].splines[0].points[-1].co[:3])
wrist_before=right.matrix_world@right.pose.bones['Wrist.R'].head
with open(ROOT+'/qa/star-loading/anatomy-before.json') as f:original_audit=json.load(f)
original_right=next(r for r in original_audit['rigs'] if r['name']=='ARM_Right_Hand')
before_wrist=next(b for b in original_right['bones'] if b['name']=='Wrist.R')['rotationDegrees'][2]
right.pose.bones['Forearm.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(28))
right.pose.bones['Wrist.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(18))
# Twist helpers are siblings, not a serial wrist chain. They correctly inherit
# Forearm.R's orientation. Adding the same bend again would double-transform
# their weighted skin; no artificial axial twist is needed for this pose.
for name in ['Forearm_Twist_A.R','Forearm_Twist_B.R']:
    right.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),0)
right.pose.bones['Thumb_Metacarpal.R'].rotation_quaternion=(
    Quaternion((0,1,0),math.radians(6)) @ Quaternion((1,0,0),math.radians(4)))
for name,angle in [('Thumb_Proximal.R',10),('Thumb_Distal.R',7),
                   ('Thumb_MCP_Volume.R',5),('Thumb_IP_Volume.R',3.5)]:
    right.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),math.radians(angle))
bpy.context.view_layer.update()
right.location+=wrist_before-(right.matrix_world@right.pose.bones['Wrist.R'].head)
bpy.context.view_layer.update()

def limit(name,mins,maxs):
    bone=right.pose.bones[name]
    c=bone.constraints.get('Anatomy_Local_Limit') or bone.constraints.new('LIMIT_ROTATION')
    c.name='Anatomy_Local_Limit';c.owner_space='LOCAL'
    for axis,lo,hi in zip('xyz',mins,maxs):
        setattr(c,'use_limit_'+axis,True)
        setattr(c,'min_'+axis,math.radians(lo));setattr(c,'max_'+axis,math.radians(hi))
limit('Wrist.R',(-35,-45,-22),(35,45,22))
limit('Thumb_Metacarpal.R',(-10,-25,-12),(35,25,12))
limit('Thumb_Proximal.R',(-5,-10,-10),(55,10,10))
limit('Thumb_Distal.R',(-5,-7,-7),(65,7,7))
bpy.context.view_layer.update()
assert fingerprint(left)==left_before, 'Unaffected hand changed'

# Retain the route and axle endpoint. Surface radii are remeasured against the
# corrected mesh by the companion routing script, not forced back onto old tips.
report={'affectedRig':right.name,'anatomicalSide':'right','renderSide':'left',
        'wristZBeforeDegrees':before_wrist,'wristZAfterDegrees':18,
        'forearmZDegrees':28,'leftRigFingerprint':left_before,
        'leftRigUnchanged':fingerprint(left)==left_before,
        'geometryAndWeightsEdited':False,'originalClipsEdited':False,
        'existingTrickAction':None,'axle':list(axle),
        'note':'Only the static trick pose exists; four supplied articulation clips will be checked separately. No catches or release choreography authored.'}
with open(ROOT+'/qa/star-loading/anatomy-correction.json','w') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
