import bpy,block_arrival,math

def prepare():
    block_arrival.build(render=False)
    for name in ['Star_Loading_R','Star_Loading_L']:
        action=bpy.data.actions[name]
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for key in fc.keyframe_points:
                            key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
    # Keep inactive digits tucked until the approaching index has cleared.
    r=bpy.data.objects['ARM_Right_Hand'];bpy.context.scene.frame_set(160)
    values={b.name:b.rotation_quaternion.copy() for b in r.pose.bones if b.name.startswith(('Thumb_','Index_'))}
    z=r.location.z
    for name,q in values.items():
        r.pose.bones[name].rotation_quaternion=q
        r.pose.bones[name].keyframe_insert('rotation_quaternion',frame=166.6,group=name)
    r.location.z=z-.008;r.keyframe_insert('location',index=2,frame=166.6)
    for layer in r.animation_data.action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
    bpy.context.scene.frame_start=1
    bpy.context.scene.frame_end=round(block_arrival.POSES[-1]['t']*60)+1
    print('Prepared corrected skeletal choreography')
