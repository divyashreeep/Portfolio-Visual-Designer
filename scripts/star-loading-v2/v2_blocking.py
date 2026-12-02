"""V2 skeletal blocking derivative. Source clips and meshes remain untouched."""
import bpy,sys,math,json,copy
from mathutils import Vector,Quaternion
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading-v2');sys.path.insert(0,ROOT+'/scripts/star-loading');import block_arrival as base
import v2_route as anatomy_route
base.anatomy_route=anatomy_route
FINAL=json.load(open(ROOT+'/qa/star-loading-v2/final-pose-state.json'))
OUT=ROOT+'/qa/star-loading-v2'
POSES=copy.deepcopy(base.POSES)
for p in POSES:
 for side in 'RL':
  value=list(p[side]);value[0]=list(value[0]);value[2]=min(value[2],8 if side=='R' else 12)
  if side=='R':value[0][0]-=.025
  else:value[0][0]-=.02
  p[side]=value
 p.pop('offset',None)
 if p['t']==2.25:p['R'][0]=[-.065,0,-.025];p['R'][1]=12;p['spread']=True
 if p['t']==2.65:
  p['R'][0]=[-.065,0,-.025];p['R'][1]=20;p['L'][2]=8;p['leftRoll']=-25;p['L'][1]=70;p['indexFraction']=.5;p['spread']=True;p['catchIndexCurl']=8
 if p['t']==2.95:p['R'][0]=[-.065,0,-.025];p['R'][1]=12;p['spread']=True
 if p['t']==3.3:p['R'][0]=[-.075,0,-.085];p['R'][1]=12;p['spread']=True
 if p['t']>=3.6:p['finalBlend']=min(1,(p['t']-3.3)/.55)
 if p['t']>=4.1:p['finalBlend']=1
# Add the contact moment explicitly before the final finger folds over the front.
pre=copy.deepcopy(next(p for p in POSES if p['t']==3.85));pre['t']=3.75;pre['finalBlend']=1;pre['mountApproach']=True;POSES.append(pre);POSES.sort(key=lambda p:p['t'])
hold=copy.deepcopy(next(p for p in POSES if p['t']==4.1));hold['t']=4.35;hold['holdBreath']=True;POSES.append(hold);POSES.sort(key=lambda p:p['t'])

def apply_final(side,blend=1):
 rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'];f=FINAL[side]
 rig.location=rig.location.lerp(Vector(f['location']),blend);rig.rotation_quaternion=rig.rotation_quaternion.slerp(Quaternion(f['rotation']),blend)
 for bone in rig.pose.bones:bone.rotation_quaternion=bone.rotation_quaternion.slerp(Quaternion(f['bones'][bone.name]),blend)
 bpy.context.view_layer.update()

def apply(p):
 for side in 'RL':
  rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'];rig.animation_data.action=None;rig.rotation_quaternion=Quaternion((0,0,1),math.pi);base.apply_hand(side,p[side])
 if p.get('fitRing'):base.fit_ring()
 if p.get('leftRoll'):base.roll_left(p['leftRoll'],p['L'][1])
 if p.get('rightRoll'):base.roll_right(p['rightRoll'],p['R'][1])
 if p.get('correctedThumb'):base.corrected_thumb()
 if p.get('thumbTuck'):base.tuck_thumb()
 if p.get('spread'):
  r=bpy.data.objects['ARM_Right_Hand'];r.pose.bones['Ring_Metacarpal.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(-15));r.pose.bones['Middle_Metacarpal.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(12));bpy.context.view_layer.update()
 if p.get('leftIndexSpread'):
  rig=bpy.data.objects['ARM_Left_Hand'];q=Quaternion((0,0,1),math.radians(p['leftIndexSpread']))@rig.pose.bones['Index_Proximal.L'].rotation_quaternion;rig.pose.bones['Index_Proximal.L'].rotation_quaternion=q
  h=rig.pose.bones.get('Index_MCP_Volume.L')
  if h:h.rotation_quaternion=Quaternion((1,0,0),0).slerp(q,.5)
  bpy.context.view_layer.update()
 if p.get('catchIndexCurl'):
  rig=bpy.data.objects['ARM_Left_Hand'];bone=rig.pose.bones['Index_Middle.L'];bone.rotation_quaternion=bone.rotation_quaternion@Quaternion((1,0,0),math.radians(p['catchIndexCurl']))
  h=rig.pose.bones.get('Index_PIP_Volume.L')
  if h:h.rotation_quaternion=Quaternion((1,0,0),0).slerp(bone.rotation_quaternion,.5)
  bpy.context.view_layer.update()
 if p.get('acquire'):base.acquire(p['acquire'],p.get('indexFraction',.5))
 if 'finalBlend'in p:
  for side in 'RL':apply_final(side,p['finalBlend'])
 if p.get('holdBreath'):
  r=bpy.data.objects['ARM_Right_Hand'];l=bpy.data.objects['ARM_Left_Hand'];r.location.z+=.00025;l.location.z+=.00020
  r.pose.bones['Wrist.R'].rotation_quaternion=r.pose.bones['Wrist.R'].rotation_quaternion@Quaternion((0,0,1),math.radians(.12))
 if p.get('mountApproach'):
  rig=bpy.data.objects['ARM_Right_Hand'];rig.pose.bones['Middle_Proximal.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(-10))@Quaternion((1,0,0),math.radians(80));rig.pose.bones['Middle_MCP_Volume.R'].rotation_quaternion=Quaternion((1,0,0),0).slerp(rig.pose.bones['Middle_Proximal.R'].rotation_quaternion,.5)
 if p['t']>4.65:
  t=p['t'];r=bpy.data.objects['ARM_Right_Hand'];l=bpy.data.objects['ARM_Left_Hand']
  def e(a,b):u=max(0,min(1,(t-a)/(b-a)));return u*u*(3-2*u)
  def bend(rig,name,angle):
   q=Quaternion((1,0,0),math.radians(angle))
   if name=='Middle_Proximal.R':q=Quaternion((0,0,1),math.radians(-10*(1-e(5.84,6.1))))@q
   rig.pose.bones[name].rotation_quaternion=q
  bend(r,'Middle_Proximal.R',90-75*e(4.65,5.84));bend(r,'Middle_Middle.R',67.8-55*e(4.65,5.84));bend(r,'Middle_Distal.R',13.38-7*e(4.65,5.84))
  bend(r,'Thumb_Proximal.R',18*e(4.84,5.05));bend(r,'Thumb_Distal.R',10*e(4.84,5.05))
  bend(r,'Ring_Proximal.R',45+15*e(5.2,5.5));bend(l,'Index_Proximal.L',4.6+20*e(5.02,5.3));bend(l,'Thumb_Proximal.L',5.7+25*e(5.38,5.65))
  for rig,side in [(r,'R'),(l,'L')]:
   for finger in ['Thumb','Middle','Ring']:
    for helper,part in [('MCP_Volume','Proximal'),('PIP_Volume','Middle'),('DIP_Volume','Distal'),('IP_Volume','Distal')]:
     h=rig.pose.bones.get(f'{finger}_{helper}.{side}');j=rig.pose.bones.get(f'{finger}_{part}.{side}')
     if h and j:h.rotation_quaternion=Quaternion((1,0,0),0).slerp(j.rotation_quaternion,.5)
  r.location+=Vector((-.08,0,-.28))*e(5.72,6.1);l.location+=Vector((.08,0,-.28))*e(5.48,6.1)
 bpy.context.view_layer.update()

def surface(name):
 points,_=anatomy_route.refresh(route=[name],touch=base.index_touch() if name=='B' else name,write=False);return points[0]

def tangent(name,previous):
 _,cs=anatomy_route.refresh(route=[name],write=False);center,front,across,_,_=cs[name];v=Vector(previous)-center
 alpha=math.atan2(v.dot(across),v.dot(front));distance=math.hypot(v.dot(across),v.dot(front));radius=.006
 for _ in range(4):
  delta=math.acos(min(1,radius/max(distance,1e-8)));choices=[alpha-delta,alpha+delta]
  phi=min(choices,key=lambda a:abs((a+math.pi)%math.tau-math.pi))
  pts,_=anatomy_route.refresh(route=[name],touch={'name':name,'angle':phi},write=False);point=pts[0];radius=(point-center).length
 # A bone-centred circular estimate is only a seed: validate the actual
 # deformed skin/nail silhouette before accepting the catch tangent.
 for shift in [0,.02,-.02,.04,-.04,.07,-.07,.1,-.1,.15,-.15,.22,-.22,.32,-.32,.45,-.45]:
  candidate=phi+shift;pts,_=anatomy_route.refresh(route=[name],touch={'name':name,'angle':candidate},write=False);test=pts[0];v=test-Vector(previous);end=test+v*1.7;clear=True
  for tree in anatomy_route.LAST_TREES.values():
   for a,b in [(Vector(previous),test),(test,end)]:
    d=b-a
    if d.length>1e-6 and tree.ray_cast(a,d.normalized(),d.length)[0] is not None:clear=False;break
   if not clear:break
  if clear:return test,candidate
 return point,phi

def catch_axle(name,route,factor):
 current=surface(route[-1]).lerp(surface(name),factor);angle=0
 for _ in range(4):
  path,_=anatomy_route.refresh(axle=current,route=route,write=False)
  p,angle=tangent(name,path[-2]);current=path[-2].lerp(p,factor)
 path,contacts=anatomy_route.refresh(axle=current,route=route,write=False)
 center,front,across,_,_=contacts[route[-1]];v=path[-2]-center
 return current,angle,math.atan2(v.dot(across),v.dot(front))

def build():
 scene=bpy.context.scene;scene.render.fps=60
 actions={side:bpy.data.actions.new('V2_Star_Loading_'+side) for side in 'RL'}
 for action in actions.values():action.use_fake_user=True
 apply(next(p for p in POSES if p['t']==1.4));throw_target,cAngle,pExit=catch_axle('C',['P'],1.65);angles={'C':cAngle};hints=[{'contact':'P','time':1.4,'end':1.5,'angle':pExit}]
 rows=[]
 for p in POSES:
  t=p['t'];scene.frame_set(round(t*60)+1);apply(p)
  for side in 'RL':
   rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand'];rig.animation_data.action=actions[side];rig.keyframe_insert('location',frame=t*60+1);rig.keyframe_insert('rotation_quaternion',frame=t*60+1)
   for bone in rig.pose.bones:bone.keyframe_insert('rotation_quaternion',frame=t*60+1,group=bone.name)
  P=surface('P');C=surface('C')
  if t<=.75:axle=P+Vector((.008,-.012,-.03))
  elif t<=1.4:
   u=(t-.75)/.65;axle=(P+Vector((.008,-.012,-.03))).lerp(throw_target,u*u)
  elif t<3.3:axle=C+Vector((.008,-.018,-.085))
  elif t==3.3:
   axle,angles['A'],cExit=catch_axle('A',['P','B','E','C'],1.85);hints.append({'contact':'C','time':3.3,'end':3.4,'angle':cExit})
  elif t<3.75:axle=Vector((-.11,-.12,-.065))
  elif t==3.75:
   axle,angles['D'],aExit=catch_axle('D',['P','B','E','C','A'],2.4);hints.append({'contact':'A','time':3.75,'end':3.85,'angle':aExit})
  elif t==3.85:axle=Vector(rows[-1]['axle']).lerp(Vector((-.015,-.045,-.095)),.45)
  elif t<=4.65:axle=Vector((-.015,-.045,-.0946 if p.get('holdBreath') else -.095))
  else:
   controls={4.75:(-.04,-.07,-.10),4.94:(-.07,-.085,-.10),5.12:(-.08,-.09,-.10),5.3:(-.04,-.1,-.07),5.48:(.015,-.09,-.04),5.8:(.07,-.08,.0),6.1:(.045,-.065,.025)}
   axle=Vector(controls.get(round(t,2),(-.015,-.045,-.095)))
  rows.append({'time':t,'axle':list(axle)})
 for action in actions.values():
  for layer in action.layers:
   for strip in layer.strips:
    for cb in strip.channelbags:
     for fc in cb.fcurves:
      for key in fc.keyframe_points:key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
 # Clear the hand's silhouette in depth before the thumb catches the cord.
 # The previous direct interpolation swept the last span across the pinky.
 rows.extend([{'time':3.18,'axle':[-.15,-.17,-.08]},
              {'time':3.40,'axle':[-.16,-.18,-.06]},
              {'time':3.50,'axle':[-.12,-.16,-.065]}]);rows.sort(key=lambda row:row['time'])
 from polish_finger_keys import bake
 bake()
 scene.frame_start=1;scene.frame_end=367;scene.frame_set(247);json.dump({'poses':rows,'contactAngles':angles,'exitHints':hints},open(OUT+'/v2-blocking.json','w'),indent=2)
 bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/blender/star-loading-v2/stage2-blocking.blend');print('Saved V2 blocking',len(rows))
if __name__=='__main__':
 bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];build()
