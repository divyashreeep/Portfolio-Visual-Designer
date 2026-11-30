import bpy,json
for side in ['Right','Left']:
    ob=bpy.data.objects[side+'_Hand_Skin'];rig=bpy.data.objects['ARM_'+side+'_Hand']
    print('CAP_SURVEY',side,{a:(min(v.co[i] for v in ob.data.vertices),max(v.co[i] for v in ob.data.vertices)) for i,a in enumerate('XYZ')})
    print('FOREARM',[(b.name,list(b.head_local),list(b.tail_local)) for b in rig.data.bones if b.name.startswith('Forearm.')])
