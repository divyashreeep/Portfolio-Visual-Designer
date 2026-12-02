"""Bake restrained finger breakdowns into the existing V2 actions."""
import bpy,math
from mathutils import Quaternion
# Anatomical MCP spread and sagittal flexion only. No lateral PIP/DIP bends.
RULES=[
 ('Index_Distal.R',(1,0,0),[(2.02,0),(2.17,-4),(2.23,-4),(2.30,0)]),
 ('Middle_Middle.R',(1,0,0),[(2.25,0),(2.32,4),(2.35,4),(2.43,0)]),
 ('Pinky_Proximal.R',(1,0,0),[(2.95,0),(3.15,20),(3.40,20),(3.60,0)]),
 ('Index_Proximal.R',(1,0,0),[(3.30,0),(3.45,-5),(3.74,-5),(3.85,0)]),
 ('Index_Proximal.L',(1,0,0),[(5.56,0),(5.65,-12),(5.73,-12),(5.80,0)]),
 ('Middle_Middle.R',(1,0,0),[(5.05,0),(5.17,12),(5.19,12),(5.23,0)]),
 ('Ring_Metacarpal.R',(0,0,1),[(5.12,0),(5.23,10),(5.27,10),(5.38,0)]),
]
def amount(keys,t):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if a<=t<=b:
   u=(t-a)/(b-a);return x+(y-x)*u*u*(3-2*u)
 return 0
def bake():
 scene=bpy.context.scene;frames=[]
 # Read the complete base motion before inserting keys; otherwise inserting
 # the next breakdown would change the curve being sampled in the same pass.
 for frame in range(367):
  scene.frame_set(frame+1);snapshot={}
  for name,axis,keys in RULES:
   side=name[-1];rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
   snapshot[name]=rig.pose.bones[name].rotation_quaternion.copy()
  frames.append(snapshot)
 for frame,snapshot in enumerate(frames):
  scene.frame_set(frame+1)
  for name,axis,keys in RULES:
   t=frame/60
   if not keys[0][0]-.02<=t<=keys[-1][0]+.02:continue
   side=name[-1];rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'];bone=rig.pose.bones[name]
   bone.rotation_quaternion=snapshot[name]@Quaternion(axis,math.radians(amount(keys,t)))
   bone.keyframe_insert('rotation_quaternion',frame=frame+1,group=bone.name)
   finger,part=name.split('.')[0].split('_',1);helper={'Proximal':'MCP_Volume','Middle':'PIP_Volume','Distal':'DIP_Volume'}.get(part)
   h=rig.pose.bones.get(f'{finger}_{helper}.{side}') if helper else None
   if h:h.rotation_quaternion=Quaternion((1,0,0),0).slerp(bone.rotation_quaternion,.5);h.keyframe_insert('rotation_quaternion',frame=frame+1,group=h.name)
