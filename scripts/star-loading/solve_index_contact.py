import bpy,sys,json,math
from mathutils.bvhtree import BVHTree
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path.insert(0,ROOT+'/scripts/star-loading')
import block_arrival as block
scene=bpy.context.scene
for n in ['ARM_Right_Hand','ARM_Left_Hand']:bpy.data.objects[n].animation_data.action=None
pose=next(p for p in block.POSES if p['t']==2.65)
block.apply_hand('R',pose['R'])
if pose.get('thumbTuck'):block.tuck_thumb()
right_roll=globals().get('INDEX_RIGHT_ROLL',-60)
block.roll_right(right_roll,pose['R'][1])
def tree(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    result=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons]);ev.to_mesh_clear();return result
fixed={o.name:tree(o) for o in scene.objects if o.type=='MESH' and o.name.startswith('Right_')}
trials=[];winner=None
for tilt in [60,70,80,45]:
    if winner:break
    for roll in [-45,-60,-30,0,45]:
        if winner:break
        for fraction in [.3,.6,.85]:
            block.apply_hand('L',((.12,-.075,-.055),tilt,18,[.16,.08,.8,1.05,1.1]))
            block.roll_left(roll,tilt);block.acquire('B',fraction)
            row=block.route_pose(2.65,None)
            points=[p.co.xyz.copy() for p in bpy.data.curves['Star_Static_Route'].splines[0].points]
            dynamic={o.name:tree(o) for o in scene.objects if o.type=='MESH' and o.name.startswith('Left_')}
            overlap=len(fixed['Right_Hand_Skin'].overlap(dynamic['Left_Hand_Skin']))
            hits=[]
            for name,bvh in dict(fixed,**dynamic).items():
                for i,(a,b) in enumerate(zip(points,points[1:])):
                    v=b-a
                    if v.length<.00001:continue
                    hit,normal,face,distance=bvh.ray_cast(a,v.normalized(),v.length)
                    if hit is not None:hits.append((name,i))
            record={'rightRoll':right_roll,'tilt':tilt,'roll':roll,'fraction':fraction,'overlap':overlap,'threadHits':hits,'wrist':list(bpy.data.objects['ARM_Left_Hand'].matrix_world@bpy.data.objects['ARM_Left_Hand'].pose.bones['Wrist.L'].head)}
            trials.append(record)
            if not hits and not overlap:
                winner=record;break
with open(ROOT+'/qa/star-loading/index-contact-fit.json','w') as f:json.dump({'winner':winner,'trials':trials},f,indent=2)
print(json.dumps({'winner':winner,'trials':len(trials)}))
if winner:
    scene.render.filepath=ROOT+'/qa/star-loading/index-contact-fit.png';bpy.ops.render.render(write_still=True)
