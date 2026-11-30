"""Five review views; restore production-proof camera/render settings afterward."""
import bpy, sys, os, math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import anatomy_route
scene=bpy.context.scene;scene.frame_set(1);anatomy_route.refresh()
original=scene.camera;size=(scene.render.resolution_x,scene.render.resolution_y);samples=scene.cycles.samples
rig=bpy.data.objects['ARM_Right_Hand']
wrist=rig.matrix_world@rig.pose.bones['Wrist.R'].head
thumb=rig.pose.bones['Thumb_Proximal.R'];thumb_center=rig.matrix_world@thumb.head.lerp(thumb.tail,.6)
views=[('front',original.location.copy(),None,original.data.ortho_scale),
       ('side',Vector((-.6,-.03,.05)),Vector((-.025,-.02,.025)),.28),
       ('three-quarter',Vector((-.4,-.65,.25)),Vector((-.025,-.025,.025)),.31),
       ('wrist',wrist+Vector((.025,-.5,.07)),wrist+Vector((0,0,.006)),.115),
       ('thumb',thumb_center+Vector((.09,-.5,.09)),thumb_center,.115)]
scene.render.resolution_x=1280;scene.render.resolution_y=800;scene.cycles.samples=24
for name,location,target,scale in views:
    camera=bpy.data.objects.get('Anatomy_Camera_'+name)
    if not camera:
        camera=bpy.data.objects.new('Anatomy_Camera_'+name,original.data.copy());scene.collection.objects.link(camera)
    camera.location=location
    camera.rotation_euler=original.rotation_euler if target is None else (target-location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale;scene.camera=camera
    scene.render.filepath=ROOT+'/qa/star-loading/anatomy-'+name+'.png'
    bpy.ops.render.render(write_still=True)
scene.camera=original;scene.render.resolution_x,scene.render.resolution_y=size;scene.cycles.samples=samples
print('Rendered front, side, three-quarter, wrist, thumb')
