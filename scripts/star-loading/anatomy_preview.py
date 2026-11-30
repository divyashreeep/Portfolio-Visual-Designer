"""Render/validate review frames in bounded batches, leaving the other hand fixed."""
import bpy, json, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import anatomy_route

def batch(start,end):
    scene=bpy.context.scene
    scene.camera=bpy.data.objects['Anatomy_Camera_front']
    scene.render.resolution_x=800;scene.render.resolution_y=500;scene.cycles.samples=12
    out=ROOT+'/qa/star-loading/anatomy-preview-frames'
    os.makedirs(out,exist_ok=True)
    reports=[]
    for frame in range(start,end+1):
        scene.frame_set(frame)
        points,contacts=anatomy_route.refresh()
        deps=bpy.context.evaluated_depsgraph_get();hits=[]
        for ob in [o for o in scene.objects if o.type=='MESH' and o.name.startswith(('Left_','Right_'))]:
            ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
            tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons])
            ev.to_mesh_clear()
            for i,(a,b) in enumerate(zip(points,points[1:])):
                d=b-a
                if d.length<.00001:continue
                h,n,f,distance=tree.ray_cast(a,d.normalized(),d.length)
                if h is not None:hits.append({'mesh':ob.name,'segment':i})
        reports.append({'frame':frame,'intersections':hits})
        if frame%2==1:
            scene.render.filepath=out+f'/frame{(frame-1)//2:04d}.png'
            bpy.ops.render.render(write_still=True)
    with open(ROOT+f'/qa/star-loading/anatomy-preview-audit-{start}-{end}.json','w') as f:json.dump(reports,f,indent=2)
    print(json.dumps({'frames':[start,end],'framesWithIntersections':[r for r in reports if r['intersections']]}))
