"""Measure the existing forearm ends; never edit the mesh or animation."""
import bpy,json,os,sys
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
scene=bpy.context.scene
objects=[bpy.data.objects[s+'_Hand_Skin'] for s in ['Right','Left']]
for side in ['Right','Left']:
    rig=bpy.data.objects['ARM_'+side+'_Hand']
    assert rig.name in scene.objects and rig.animation_data.action.name.startswith(('Star_Loading_','V2_Star_Loading_'))
indices=[]
for ob in objects:
    base=min(v.co.z for v in ob.data.vertices)
    indices.append([v.index for v in ob.data.vertices if v.co.z<=base+.004])
rows=[];tip_rows=[]
for frame in range(367):
    scene.frame_set(frame+1);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();caps=[]
    for ob,selected in zip(objects,indices):
        ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
        points=[ob.matrix_world@mesh.vertices[i].co for i in selected]
        low=[min(p[a] for p in points) for a in range(3)];high=[max(p[a] for p in points) for a in range(3)]
        caps.extend([[high[a] if corner&(1<<a) else low[a] for a in range(3)] for corner in range(8)])
        ev.to_mesh_clear()
    rows.append(caps)
    tips=[]
    for index,(side,finger) in enumerate([('R','Middle'),('L','Index'),('R','Ring'),('L','Thumb'),('R','Thumb'),('R','Middle')]):
        rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
        bone=rig.pose.bones[finger+'_Distal.'+side]
        tip=rig.matrix_world@(bone.tail+(bone.tail-bone.head).normalized()*.002)
        if index==0 and frame<85:
            upper=[]
            for digit in ['Thumb','Index','Middle','Ring','Pinky']:
                b=rig.pose.bones[digit+'_Distal.R']
                upper.append(rig.matrix_world@(b.tail+(b.tail-b.head).normalized()*.002))
            tip=max(upper,key=lambda p:p.z+.075/1.1*p.y)
        tips.append(list(tip))
    tip_rows.append(tips)
target=ROOT+('/qa/star-loading-v2/forearm-caps.json' if '--v2' in sys.argv else '/qa/star-loading/forearm-caps.json')
with open(target,'w') as f:json.dump({'source':bpy.data.filepath,'fps':60,'frames':rows,'tips':tip_rows,'endBandMetres':.004,'vertexCounts':[len(i) for i in indices],'hands':['Right','Left']},f,separators=(',',':'))
print('CAP_BAKE',json.dumps({'frames':len(rows),'vertices':[len(i) for i in indices],'output':target}))
