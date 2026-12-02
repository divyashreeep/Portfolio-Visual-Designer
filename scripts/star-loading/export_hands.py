"""Export only the existing rigs/skins, preserving the source and active clips."""
import bpy, os, json
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'

def run(target=None):
    selected=list(bpy.context.selected_objects)
    active=bpy.context.view_layer.objects.active
    objects=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' or
             (o.type=='MESH' and o.name.startswith(('Right_Hand','Left_Hand','Right_Nail','Left_Nail')))]
    try:
        for o in bpy.context.scene.objects:o.select_set(False)
        for o in objects:o.select_set(True)
        bpy.context.view_layer.objects.active=next(o for o in objects if o.type=='ARMATURE')
        target=target or ROOT+'/public/assets/star-hands.glb'
        result=bpy.ops.export_scene.gltf(filepath=target,export_format='GLB',use_selection=True,use_active_scene=True,
            export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_frame_range=True,
            export_force_sampling=True,export_frame_step=1,export_anim_slide_to_zero=True,
            export_def_bones=True,export_rest_position_armature=True,export_bake_animation=True,
            export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=6,
            export_draco_position_quantization=16,export_draco_generic_quantization=16,
            export_morph=False,export_cameras=False,export_lights=False)
        print(json.dumps({'result':list(result),'bytes':os.path.getsize(target),'objects':[o.name for o in objects]}))
    finally:
        for o in objects:o.select_set(False)
        for o in selected:o.select_set(True)
        bpy.context.view_layer.objects.active=active
