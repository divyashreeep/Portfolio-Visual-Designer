"""Separate close-up QA cameras; does not save or modify source cameras/assets."""
import bpy,sys,os
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
scene=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=scene
camera=bpy.data.objects.new('Contact_Review_Camera',bpy.data.cameras.new('Contact_Review_Lens'));scene.collection.objects.link(camera);scene.camera=camera
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=800;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.film_transparent=False
scene.render.image_settings.file_format='PNG'
bpy.data.curves['Star_Static_Route'].bevel_depth=.00042
folder=ROOT+'/qa/star-loading-v2/contact-review';os.makedirs(folder,exist_ok=True)
cases=[(2.3,'E','ring-wrap-138'),(4.35,'A','thumb-hold-261'),(5.8,'P','loop-release-348')]
if '--thumb-exit' in sys.argv:cases=[(301/60,'C','left-thumb-exit-301')]
for time,contact,label in cases:
    data=motion.evaluate(time);points=data['collars'][contact];target=sum(points,Vector())/len(points)
    camera.data.type='ORTHO';camera.data.ortho_scale=.055
    camera.location=target+Vector((.025,-.15,.08));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=folder+'/'+label+'.png';bpy.ops.render.render(write_still=True)
    print('CONTACT_RENDER',label,flush=True)
