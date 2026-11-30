"""Check the current proof against all evaluated hand and nail meshes."""
import bpy, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
points=[Vector(p.co[:3]) for p in bpy.data.curves['Star_Static_Route'].splines[0].points]
hits=[]; tested=[]
for ob in [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('Left_','Right_'))]:
    evaluated=ob.evaluated_get(deps);mesh=evaluated.to_mesh()
    tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons])
    evaluated.to_mesh_clear();tested.append(ob.name)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        delta=b-a
        if delta.length<.00001:continue
        hit,normal,face,distance=tree.ray_cast(a,delta.normalized(),delta.length)
        if hit is not None:hits.append({'mesh':ob.name,'segment':i,'position':list(hit)})
report={'scope':'static pose only; not moving-clip validation','meshes':tested,'curvePoints':len(points),'intersections':hits,'pass':not hits}
with open(ROOT+'/qa/star-loading/static-contact-collision-audit.json','w') as f:json.dump(report,f,indent=2)
print(json.dumps(report))
