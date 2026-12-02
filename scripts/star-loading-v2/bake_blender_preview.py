"""Bake a self-contained Blender review derivative from validated runtime data.

The logical route and original source models remain separate and untouched.
This file can play normally in Blender without a frame-change Python handler.
"""
import bpy,sys,json,os,math
from mathutils import Matrix,Vector
from bpy_extras import anim_utils
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';folder=ROOT+'/qa/star-loading-v2'
scene=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=scene
if '--contact-v4' in sys.argv:
 assert not json.load(open(ROOT+'/qa/string-contact-v4/desktop-final-radius.json'))['belowActualRadius'],'Rendered cord clearance has unresolved defects'
else:assert not json.load(open(folder+'/full-motion-audit.json'))['failures']
rows=[r for name in sorted(os.listdir(folder+'/contact-bake')) if name.endswith('.json') for r in json.load(open(folder+'/contact-bake/'+name))]
track=json.load(open(folder+'/framing-1920.json'));count=1280 if '--contact-v4' in sys.argv else 640
def sample(points):
 ds=[0.]
 for a,b in zip(points,points[1:]):ds.append(ds[-1]+(b-a).length)
 result=[];k=1
 for i in range(count+1):
  d=ds[-1]*i/count
  while k<len(points)-1 and ds[k]<d:k+=1
  result.append(points[k-1].lerp(points[k],(d-ds[k-1])/max(ds[k]-ds[k-1],1e-12)))
 return result
cord=bpy.data.curves['Star_Static_Route'];cord.animation_data_clear();cord.splines.clear();spline=cord.splines.new('POLY');spline.points.add(count);cord.bevel_depth=.00042
poses=[]
for row in rows:
 points=[Vector(p) for section in row['sections'].values() for p in section]+[Vector(row['axle'])];poses.append(sample(points))
if '--contact-v4' in sys.argv:poses=[[Vector(p) for p in row['points']] for row in json.load(open(ROOT+'/qa/string-contact-v4/native-render-samples.json'))]
for point,position in zip(spline.points,poses[0]):point.co=(*position,1.)
action=bpy.data.actions.new('V2_Preview_Continuous_Cord');action.use_fake_user=True;slot=action.slots.new(id_type='CURVE',name=cord.name);cord.animation_data_create();cord.animation_data.action=action;cord.animation_data.action_slot=slot;bag=anim_utils.action_ensure_channelbag_for_slot(action,slot)
for point in range(count+1):
 for axis in range(3):
  fc=bag.fcurves.ensure(f'splines[0].points[{point}].co',index=axis,group_name='Baked_Continuous_Cord');fc.keyframe_points.add(len(rows));fc.keyframe_points.foreach_set('co',[v for frame,pose in enumerate(poses) for v in (frame+1,pose[point][axis])])
  for key in fc.keyframe_points:key.interpolation='LINEAR'
  fc.update()
root=bpy.data.objects['RY8_Root'];spin=bpy.data.objects['RY8_Body_Spin'];anchor=bpy.data.objects['RY8_String_Axle_Anchor'];camera=scene.camera
for ob,name in [(root,'V2_Preview_Yoyo_Position'),(spin,'V2_Preview_Axle_Spin'),(camera,'V2_Preview_Website_Camera')]:
 ob.animation_data_create();old=ob.animation_data.action
 if old:old.use_fake_user=True
 ob.animation_data.action=bpy.data.actions.new(name);ob.animation_data.action.use_fake_user=True
camera.rotation_mode='QUATERNION';camera.data.type='PERSP';camera.data.sensor_fit='VERTICAL';camera.data.sensor_height=32;camera.data.lens=32/(2*math.tan(math.radians(7.2)/2));camera.data.clip_start=.01;camera.data.clip_end=100
S=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
for frame,row in enumerate(rows):
 scene.frame_set(frame+1);spin.rotation_euler.y=row['spin'];root.location=(0,0,0);bpy.context.view_layer.update();root.location=Vector(row['axle'])-anchor.matrix_world.translation
 root.keyframe_insert('location',frame=frame+1);spin.keyframe_insert('rotation_euler',frame=frame+1)
 wrapper=Matrix.Translation((track['xTrack'][frame],track['offsetY']-track['downTrack'][frame],track['offsetZ']))@Matrix.Rotation(track['pitch'],4,'X')@Matrix.Scale(track['fit'],4)@S
 matrix=wrapper.inverted()@Matrix.Translation((0,0,60));location,rotation,scale=matrix.decompose();camera.location=location;camera.rotation_quaternion=rotation;camera.keyframe_insert('location',frame=frame+1);camera.keyframe_insert('rotation_quaternion',frame=frame+1)
scene.frame_start=1;scene.frame_end=367;scene.render.fps=60;scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.frame_set(247)
target=ROOT+'/blender/star-loading-v2/'+('string-contact-v4.blend' if '--contact-v4' in sys.argv else 'star-loading-v2-contact-validated.blend');bpy.ops.wm.save_as_mainfile(filepath=target,compress=True)
report={'file':target,'bytes':os.path.getsize(target),'frames':367,'fps':60,'cordSamples':count+1,'cordAnimationCurves':len(bag.fcurves),'note':'Self-contained source choreography through 6.1 seconds. The final 6.1–8.0 second homepage handoff remains authored in the existing website.'}
json.dump(report,open(folder+'/blender-preview-bake.json','w'),indent=2);print('BLENDER_PREVIEW',json.dumps(report),flush=True)
