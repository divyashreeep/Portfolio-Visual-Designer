"""Local pose refinement against the actual corrected skinning, not bone proxies."""
import bpy,json,math
from mathutils.bvhtree import BVHTree
import block_arrival as block
ROOT=block.ROOT
def tree(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    result=BVHTree.FromPolygons([ob.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear();return result

def run(right_roll=0,attempts=None):
    rigs=[bpy.data.objects['ARM_'+s+'_Hand'] for s in ['Right','Left']]
    saved=[(r.animation_data.action,r.animation_data.action_slot) for r in rigs]
    pose=next(p for p in block.POSES if p['t']==2.65)
    trials=[];winner=None
    try:
        for r in rigs:r.animation_data.action=None
        block.apply_hand('R',pose['R']);block.tuck_thumb();block.roll_right(right_roll,pose['R'][1])
        right={o.name:tree(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Right_')}
        for tilt,roll,fraction in (attempts or [(80,-60,.85),(85,-60,.85),(80,-70,.85),(90,-60,.85),(80,-50,.85),(80,-60,.95),(90,-70,.95),(75,-60,.85)]):
            values=list(pose['L']);values[1]=tilt
            block.apply_hand('L',values);block.roll_left(roll,tilt);block.acquire('B',fraction)
            row=block.route_pose(2.65,None)
            points=[p.co.xyz.copy() for p in bpy.data.curves['Star_Static_Route'].splines[0].points]
            left={o.name:tree(o) for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Left_')}
            overlap=len(right['Right_Hand_Skin'].overlap(left['Left_Hand_Skin']));hits=[]
            for name,bvh in dict(right,**left).items():
                for i,(a,b) in enumerate(zip(points,points[1:])):
                    v=b-a
                    if v.length<1e-5:continue
                    if bvh.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append((name,i))
            record={'rightRoll':right_roll,'tilt':tilt,'roll':roll,'fraction':fraction,'overlap':overlap,'hits':hits};trials.append(record)
            if not overlap and not hits:winner=record;break
        with open(ROOT+f'/qa/star-loading/index-refinement-{right_roll}.json','w') as f:json.dump({'winner':winner,'trials':trials},f,indent=2)
        print(json.dumps({'winner':winner,'trials':len(trials)}))
    finally:
        for rig,(action,slot) in zip(rigs,saved):rig.animation_data.action=action;rig.animation_data.action_slot=slot
        bpy.context.scene.frame_set(bpy.context.scene.frame_current)
