import bpy,sys,json,hashlib,struct
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
def capture():
 s=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=s
 geometry={}
 for o in s.objects:
  if o.type=='MESH' and o.name.startswith(('Right_Hand','Left_Hand','Right_Nail','Left_Nail')):
   h=hashlib.sha256()
   for v in o.data.vertices:
    h.update(struct.pack('fff',*v.co))
    for g in v.groups:h.update(struct.pack('if',g.group,g.weight))
   for p in o.data.polygons:h.update(str(tuple(p.vertices)).encode())
   geometry[o.name]=h.hexdigest()
 return geometry,{b.name:[list(row) for row in b.matrix_basis] for b in bpy.data.objects['ARM_Left_Hand'].pose.bones},set(bpy.data.actions.keys())
scene=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=scene;scene.frame_set(247 if '--animation' in sys.argv else 1);current,left,actions=capture()
# Inspect reimport without altering the saved review scene.
bpy.ops.wm.open_mainfile(filepath=ROOT+'/blender/star-loading-v2/pre-stage1.blend');s=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=s;s.frame_set(247);baseline,left0,actions0=capture()
report={'geometryAndWeightsIdentical':current==baseline,'leftLocalPoseMaximumDifference':max(abs(left[k][i][j]-left0[k][i][j]) for k in left for i in range(4) for j in range(4)),'originalActionsRetained':sorted(actions0&actions),'missingOriginalActions':sorted(actions0-actions)}
target='stage2-source-preservation.json' if '--animation' in sys.argv else 'source-preservation.json'
with open(ROOT+'/qa/star-loading-v2/'+target,'w') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
