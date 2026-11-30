import bpy,json
from mathutils.bvhtree import BVHTree
import trick_motion

def run(t):
    trials=[]
    for offset in [0,-.004,.004,-.008,.008,-.012,.012,-.02,.02,-.03,.03,-.045,.045]:
        d=trick_motion.evaluate(t,offsets={'L':(0,offset,0)});deps=bpy.context.evaluated_depsgraph_get();hits=[];trees={}
        for ob in [o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('Left_','Right_'))]:
            ev=ob.evaluated_get(deps);mesh=ev.to_mesh();tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons]);ev.to_mesh_clear();trees[ob.name]=tree
            for i,(a,b) in enumerate(zip(d['points'],d['points'][1:])):
                v=b-a
                if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append((ob.name,i))
        overlap=len(trees['Right_Hand_Skin'].overlap(trees['Left_Hand_Skin']))
        trials.append({'offset':offset,'hits':hits,'overlap':overlap})
        if not hits and not overlap:break
    trick_motion.evaluate(t)
    print(json.dumps({'time':t,'trials':trials}))
