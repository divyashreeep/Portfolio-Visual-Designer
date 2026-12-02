import bpy,bmesh,sys,json
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';s=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=s;s.frame_set(247 if '--animation' in sys.argv else 1)
sys.path.insert(0,'C:/Users/CFT 02/.agents/skills/blender-asset-qa/scripts');import qa_check
deps=bpy.context.evaluated_depsgraph_get();objects=[o for o in s.objects if o.type=='MESH' and o.name.startswith(('Right_Hand','Left_Hand','Right_Nail','Left_Nail'))];copies=[];weld={}
for ob in objects:
 ev=ob.evaluated_get(deps);mesh=bpy.data.meshes.new_from_object(ev);bm=bmesh.new();bm.from_mesh(mesh);before=len(bm.verts);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7);bm.to_mesh(mesh);bm.free();weld[ob.name]={'originalVertices':before,'inspectionVertices':len(mesh.vertices)}
 clone=bpy.data.objects.new('INSPECT_'+ob.name,mesh);s.collection.objects.link(clone);clone.matrix_world=ob.matrix_world;copies.append(clone)
result=qa_check.run(objects=[o.name for o in copies],profile='render',eps=.00001,tol=.002,no_modifiers=True)
result['inspectionOnlyWeldMetres']=1e-7;result['explanation']='Temporary evaluated inspection copies weld coincident glTF UV-seam vertices so geometric neighbours are not misidentified as overlapping triangles. Delivered meshes and weights are unchanged.';result['weld']=weld
target='stage2-asset-qa.json' if '--animation' in sys.argv else 'asset-qa-geometric-adjacency.json'
json.dump(result,open(ROOT+'/qa/star-loading-v2/'+target,'w'),indent=2);print(json.dumps({'pass':result['pass'],'errors':result['errors'],'warnings':result['warnings']}))
