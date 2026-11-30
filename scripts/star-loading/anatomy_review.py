"""Audit supplied clips and create a joint-review clip, not trick choreography."""
import bpy, math, json, hashlib, os
from mathutils import Quaternion
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
scene=bpy.context.scene;r=bpy.data.objects['ARM_Right_Hand'];left=bpy.data.objects['ARM_Left_Hand']
base={b.name:b.matrix_basis.copy() for b in r.pose.bones}
world=r.matrix_world.copy();saved_frame=scene.frame_current
def pose_hash(rig):
    return hashlib.sha256(str((list(rig.matrix_world),[(b.name,list(b.matrix_basis)) for b in rig.pose.bones])).encode()).hexdigest()
left_hash=pose_hash(left)
clip_report=[]
for name in ['Finger_Articulation_Test','Open_And_Curl_Test','Organic_Idle_Loop','Wrist_Movement_Test']:
    action=bpy.data.actions[name]
    slot=next(s for s in action.slots if s.name_display==r.name)
    r.animation_data.action=action;r.animation_data.action_slot=slot
    maxima={};minimum_det=1;frames=range(math.floor(action.frame_range[0]),math.ceil(action.frame_range[1])+1)
    for frame in frames:
        scene.frame_set(frame);bpy.context.view_layer.update()
        for name2 in ['Wrist.R','Thumb_Metacarpal.R','Thumb_Proximal.R','Thumb_Distal.R']:
            b=r.pose.bones[name2]
            rest=b.parent.bone.matrix_local.inverted()@b.bone.matrix_local
            posed=b.parent.matrix.inverted()@b.matrix
            basis=rest.inverted()@posed
            angles=[abs(math.degrees(v)) for v in basis.to_quaternion().to_euler()]
            maxima[name2]=[max(a,c) for a,c in zip(maxima.get(name2,[0,0,0]),angles)]
            minimum_det=min(minimum_det,b.matrix.to_3x3().determinant())
        assert pose_hash(left)==left_hash,'Unaffected hand moved during source clip review'
    clip_report.append({'clip':action.name,'framesChecked':len(frames),'effectiveLocalMaxDegrees':maxima,'minimumBoneDeterminant':minimum_det})
r.animation_data.action=None
scene.frame_set(saved_frame)
for b in r.pose.bones:b.matrix_basis=base[b.name]
r.matrix_world=world
bpy.context.view_layer.update()

# Deliberately restrained test of the corrected joints around the existing
# star pose. No new catch, release, exit or homepage animation is authored.
review=bpy.data.actions.get('Anatomy_Review_Right_Only')
if review:
    raise RuntimeError('Review action already exists; inspect before replacing')
for frame,wrist,opposition,proximal,distal in [(1,18,6,10,7),(23,12,6,10,7),(46,18,6,10,7),(68,16,10,16,10),(91,18,6,10,7)]:
    scene.frame_set(frame)
    for b in r.pose.bones:b.matrix_basis=base[b.name]
    r.pose.bones['Wrist.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(wrist))
    r.pose.bones['Thumb_Metacarpal.R'].rotation_quaternion=Quaternion((0,1,0),math.radians(opposition))@Quaternion((1,0,0),math.radians(4))
    for name,angle in [('Thumb_Proximal.R',proximal),('Thumb_Distal.R',distal),('Thumb_MCP_Volume.R',proximal*.5),('Thumb_IP_Volume.R',distal*.7)]:
        r.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),math.radians(angle))
    for b in r.pose.bones:b.keyframe_insert('rotation_quaternion',frame=frame,group=b.name)
review=r.animation_data.action;review.name='Anatomy_Review_Right_Only';review.use_fake_user=True
for layer in review.layers:
    for strip in layer.strips:
        for cb in strip.channelbags:
            for fc in cb.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
scene.frame_start=1;scene.frame_end=91;scene.render.fps=30
scene.frame_set(1)
assert pose_hash(left)==left_hash
report={'scope':'All four original right-hand articulation clips, every integer frame; then a separate 3-second corrected-joint review clip. No authored trick clip exists yet.',
        'sourceClips':clip_report,'leftHandUnchanged':True,'reviewAction':review.name,
        'reviewFrames':91,'originalActionKeysEdited':False}
with open(ROOT+'/qa/star-loading/anatomy-animation-audit.json','w') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
