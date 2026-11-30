import bpy, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import block_arrival as block
with open(ROOT+'/qa/star-loading/arrival-block.json') as f:target=Vector(json.load(f)['catchTarget'])
scene=bpy.context.scene;rows=[]
saved={n:bpy.data.objects[n].animation_data.action for n in ['ARM_Right_Hand','ARM_Left_Hand']}
for n in saved:bpy.data.objects[n].animation_data.action=None
for pose in block.POSES:
    scene.frame_set(round(pose['t']*30)+1)
    for side in ['R','L']:block.apply_hand(side,pose[side])
    if pose.get('fitRing'):block.fit_ring()
    if pose.get('leftRoll'):block.roll_left(pose['leftRoll'],pose['L'][1])
    if pose.get('correctedThumb'):block.corrected_thumb()
    if pose.get('thumbTuck'):block.tuck_thumb()
    if pose.get('acquire'):block.acquire(pose['acquire'],pose.get('indexFraction',.55))
    if pose.get('offset'):block.offset_pair(pose['offset'])
    block.route_pose(pose['t'],target)
    points=[Vector(p.co[:3]) for p in bpy.data.curves['Star_Static_Route'].splines[0].points]
    deps=bpy.context.evaluated_depsgraph_get();trees={};hits=[]
    for ob in [o for o in scene.objects if o.type=='MESH' and o.name.startswith(('Left_','Right_'))]:
        ev=ob.evaluated_get(deps);m=ev.to_mesh()
        tree=BVHTree.FromPolygons([ob.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear()
        trees[ob.name]=tree
        for i,(a,b) in enumerate(zip(points,points[1:])):
            d=b-a
            if d.length<.00001:continue
            hit,normal,face,distance=tree.ray_cast(a,d.normalized(),d.length)
            if hit is not None:hits.append({'mesh':ob.name,'segment':i})
    overlap=trees['Right_Hand_Skin'].overlap(trees['Left_Hand_Skin'])
    bounds=[]
    for ob in [o for o in scene.objects if o.type=='MESH' and o.name.startswith('RY8') and not o.hide_render]:
        for corner in ob.bound_box:
            p=world_to_camera_view(scene,scene.camera,ob.matrix_world@Vector(corner));bounds.append((p.x,p.y))
    rows.append({'time':pose['t'],'threadIntersections':hits,'handSurfaceOverlapPairs':len(overlap),
                 'yoyoBounds':{'xMin':min(p[0] for p in bounds),'xMax':max(p[0] for p in bounds),'yMin':min(p[1] for p in bounds),'yMax':max(p[1] for p in bounds)}})
for n,action in saved.items():bpy.data.objects[n].animation_data.action=action
with open(ROOT+'/qa/star-loading/blocking-audit.json','w') as f:json.dump(rows,f,indent=2)
print(json.dumps({'goldenPoses':len(rows),'failedContacts':[r for r in rows if r['threadIntersections'] or r['handSurfaceOverlapPairs']], 'yoyoClipped':[r['time'] for r in rows if r['time']>=.6 and (r['yoyoBounds']['yMin']<0 or r['yoyoBounds']['xMin']<0 or r['yoyoBounds']['xMax']>1 or r['yoyoBounds']['yMax']>1)]}))
