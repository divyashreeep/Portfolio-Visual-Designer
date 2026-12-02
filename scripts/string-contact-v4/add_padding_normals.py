"""Keep the approved screen-space thickness clear on smaller viewports."""
import bpy,sys,json,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];folder=ROOT+'/qa/star-loading-v2';rows=json.load(open(folder+'/render-curve.json'));order=['P','B','E','C','A','D'];audit=[]
for row in rows:
 motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False);trees=list(motion.anatomy_route.LAST_TREES.values());normals=[];contacts=[]
 for value,owner in zip(row['points'],row['owners']):
  point=Vector(value);nearest=[tree.find_nearest(point,.0015) for tree in trees];nearest=[r for r in nearest if r[0] is not None]
  if nearest:
   hit,normal,_,distance=min(nearest,key=lambda r:r[3]);direction=(point-hit).normalized() if distance>1e-8 else normal
   u=max(0,min(1,(.0015-distance)/.0003));weight=u*u*(3-2*u);normals.append(list(direction*weight))
  else:normals.append([0,0,0])
  if owner>=0:
   name=order[owner];_,side,finger,part,fraction=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
   intended=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],motion.anatomy_route.LAST_TREES[('Right' if side=='R' else 'Left')+'_Nail_'+finger]]
   distance=min(tree.find_nearest(point)[3] for tree in intended);contacts.append((name,distance))
 row['normals']=normals
 audit.append({'frame':row['frame'],'minimum':min((d for _,d in contacts),default=None),'maximum':max((d for _,d in contacts),default=None),'violations':[(n,d) for n,d in contacts if d<.000419 or d>.00081]})
 if row['frame']%60==0:print('RENDER_OWNER_AUDIT',row['frame'],len(audit[-1]['violations']),flush=True)
json.dump(rows,open(folder+'/render-curve.json','w'),separators=(',',':'))
json.dump({'frames':len(rows),'violatingFrames':[r['frame'] for r in audit if r['violations']],'rows':audit},open(ROOT+'/qa/string-contact-v4/render-owner-audit.json','w'),indent=2)
print('RENDER_OWNER_RESULT',[r['frame'] for r in audit if r['violations']],flush=True)
