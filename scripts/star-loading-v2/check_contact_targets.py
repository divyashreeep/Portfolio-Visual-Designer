import bpy,sys,json
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
for t in [0,1.4,2,2.1,2.3,2.65,2.85,3,3.3,3.6,3.75,4.1,4.65,4.94,5.12,314/60,5.48,349/60,5.84]:
    d=motion.evaluate(t);hits=[]
    for name,tree in motion.anatomy_route.LAST_TREES.items():
        for i,(a,b) in enumerate(zip(d['points'],d['points'][1:])):
            v=b-a
            if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append([name,i])
    print('TARGET',t,json.dumps(hits),flush=True)
