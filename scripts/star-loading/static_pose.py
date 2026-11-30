"""Stage 2 only: validate real hand contacts before authoring the animation."""
import bpy, math, json, os
from mathutils import Vector, Quaternion

ROOT=r'C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
scene=bpy.data.scenes['Star_Loading_Working']
bpy.context.window.scene=scene
scene.frame_set(1)
for side in ['R','L']:
    rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
    rig.animation_data.action=None
    for track in rig.animation_data.nla_tracks: track.mute=True
    for bone in rig.pose.bones:
        bone.matrix_basis.identity();bone.rotation_mode='QUATERNION'
    rig.rotation_mode='QUATERNION'
    # The throwing hand shows its dorsal side; the other hand faces palm-forward.
    # Both keep fingers above the wrist; this is pronation, not negative scale.
    rig.rotation_quaternion=Quaternion((0,1,0),math.radians(62 if side=='R' else -18)) @ Quaternion((0,0,1),0 if side=='R' else math.pi)
    rig.location=(-.16,0,-.015) if side=='R' else (.14,.015,-.005)
    curls=([.08,.13,.75,1.0,1.1] if side=='R' else [.1,.08,.8,1.05,1.1])
    for finger,curl in zip(['Thumb','Index','Middle','Ring','Pinky'],curls):
        for part,factor in [('Proximal',1),('Middle',.85),('Distal',.55)]:
            bone=rig.pose.bones.get(f'{finger}_{part}.{side}')
            if bone: bone.rotation_quaternion=Quaternion((1,0,0),curl*factor)
        for part,factor in [('MCP',.5),('PIP',.7),('DIP',.7),('IP',.7)]:
            bone=rig.pose.bones.get(f'{finger}_{part}_Volume.{side}')
            if bone: bone.rotation_quaternion=Quaternion((1,0,0),curl*factor)

bpy.context.view_layer.update()
contacts={}
for name,side,finger in [('D','R','Middle'),('B','L','Index'),('E','R','Index'),('C','L','Thumb'),('A','R','Thumb')]:
    rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
    bone=rig.pose.bones[f'{finger}_Distal.{side}']
    p=rig.matrix_world @ (bone.head.lerp(bone.tail,.72))
    p.y-=.006
    contacts[name]=list(p)

# One route, not separate star edges. The middle-finger loop retains the cord;
# the final return passes its front surface before the free span to the axle.
route=['D','B','E','C','A','D']
points=[Vector(contacts[n]) for n in route]
axle=points[-1]+Vector((-.015,0,-.16));points.append(axle)
curve=bpy.data.curves.get('Star_Static_Route') or bpy.data.curves.new('Star_Static_Route','CURVE')
curve.dimensions='3D';curve.bevel_depth=.00065;curve.bevel_resolution=3;curve.splines.clear()
spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
for out,p in zip(spline.points,points):out.co=(*p,1)
obj=bpy.data.objects.get('Star_Static_Route')
if not obj:obj=bpy.data.objects.new('Star_Static_Route',curve);scene.collection.objects.link(obj)
mat=bpy.data.materials.get('Star_Thread_Blue') or bpy.data.materials.new('Star_Thread_Blue')
node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
node.inputs['Base Color'].default_value=(0,0,.603827,1);node.inputs['Roughness'].default_value=.6
curve.materials.clear();curve.materials.append(mat)
for name,coords in contacts.items():
    marker=bpy.data.objects.get('QA_Contact_'+name)
    if not marker:marker=bpy.data.objects.new('QA_Contact_'+name,None);scene.collection.objects.link(marker)
    marker.location=coords;marker.empty_display_size=.006

if not bpy.data.objects.get('RY8_Root'):
    bpy.ops.import_scene.gltf(filepath=ROOT+'/public/assets/yoyo.glb')
yoyo=bpy.data.objects['RY8_Root'];yoyo.location=axle;yoyo.rotation_mode='XYZ'
yoyo.rotation_euler=(math.pi/2,0,.55)
static=bpy.data.objects.get('RY8_String_Assembly')
if static:static.hide_render=True;static.hide_viewport=True

cam=scene.camera;cam.location=(0,-1.1,.13)
cam.rotation_euler=(Vector((0,0,.005))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.49
scene.render.resolution_x=1600;scene.render.resolution_y=1000
scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.world.use_nodes=True
next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Color'].default_value=(.93,.92,.90,1)
next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Strength'].default_value=.7
for name,loc,power,size in [('Star_Key',(-.3,-.5,.5),25,.45),('Star_Fill',(.35,-.25,.25),8,.35),('Star_Rim',(.1,.25,.4),12,.25)]:
    light=bpy.data.objects.get(name)
    if not light:
        data=bpy.data.lights.new(name,'AREA');light=bpy.data.objects.new(name,data);scene.collection.objects.link(light)
    light.location=loc;light.rotation_euler=(Vector((0,0,.02))-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=power;light.data.shape='DISK';light.data.size=size
scene.render.filepath=ROOT+'/qa/star-loading/static-star-first.png'
bpy.ops.render.render(write_still=True)
length=sum((b-a).length for a,b in zip(points,points[1:]))
with open(ROOT+'/qa/star-loading/static-contacts-first.json','w') as f:json.dump({'route':route,'contacts':contacts,'axle':list(axle),'routedLength':length},f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/blender/star-loading/star-loading-animation.blend')
print('STATIC',json.dumps({'contacts':contacts,'length':length,'image':scene.render.filepath}))
