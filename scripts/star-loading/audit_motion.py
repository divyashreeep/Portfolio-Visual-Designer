"""Audit interpolated motion, not only the authored golden poses."""
import bpy,sys,json,math
from mathutils.bvhtree import BVHTree
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import trick_motion

def batch(start,end,step=2):
    scene=bpy.context.scene;rows=[]
    for frame in range(start,end+1,step):
        t=frame/60.;data=trick_motion.evaluate(t);points=data['points']
        deps=bpy.context.evaluated_depsgraph_get();trees={};hits=[]
        for ob in [o for o in scene.objects if o.type=='MESH' and o.name.startswith(('Left_','Right_'))]:
            ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
            tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons]);ev.to_mesh_clear();trees[ob.name]=tree
            for i,(a,b) in enumerate(zip(points,points[1:])):
                v=b-a
                if v.length<1e-5:continue
                hit,normal,face,distance=tree.ray_cast(a,v.normalized(),v.length)
                if hit is not None:hits.append((ob.name,i))
        overlap=len(trees['Right_Hand_Skin'].overlap(trees['Left_Hand_Skin']))
        row={'time':t,'threadIntersections':hits,'handOverlapPairs':overlap,'woundReserve':data['woundReserve']}
        rows.append(row)
    with open(ROOT+f'/qa/star-loading/motion-audit-{start}-{end}.json','w') as f:json.dump(rows,f,indent=2)
    failures=[r for r in rows if r['threadIntersections'] or r['handOverlapPairs'] or r['woundReserve']<0]
    print(json.dumps({'frames':len(rows),'failures':len(failures),'failureTimes':[r['time'] for r in failures],'minReserve':min(r['woundReserve'] for r in rows)}))
