"""Validate every displayed cord edge and pack its existing mobile clearance field."""
import bpy,sys,json,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];folder=ROOT+'/qa/string-contact-v5'
rows=json.load(open(folder+'/final-refined-curve.json'));before=json.load(open(folder+'/before/render-curve.json'));order=['P','B','E','C','A','D'];report=[]
selection=next((a.split('=')[1] for a in sys.argv if a.startswith('--frames=')),None)
selected=set(map(int,selection.split(','))) if selection else None
if selected:
 existing=json.load(open(ROOT+'/qa/star-loading-v2/render-curve.json'))
 previous={r['frame']:r for r in json.load(open(folder+'/clearance-audit.json'))['rows']}
for index,row in enumerate(rows):
 if selected is not None and index not in selected:
  rows[index]=existing[index];report.append(previous[index]);continue
 if not 1.4<=row['time']<6.1:row['points']=before[row['frame']]['points']
 motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False)
 trees=motion.anatomy_route.LAST_TREES;normals=[];violations=[];minimum=1.;maxgap=0.;intended={}
 for owner,name in enumerate(order):
  _,side,finger,_,_=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
  intended[owner]=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],trees[('Right' if side=='R' else 'Left')+'_Nail_'+finger]]
 points=[Vector(p) for p in row['points']]
 for i,(point,owner) in enumerate(zip(points,row['owners'])):
  nearest=[t.find_nearest(point,.0015) for t in trees.values()];nearest=[r for r in nearest if r[0] is not None]
  if nearest:
   hit,normal,_,distance=min(nearest,key=lambda r:r[3]);direction=(point-hit).normalized() if distance>1e-8 else normal
   u=max(0,min(1,(.0015-distance)/.0003));normals.append(list(direction*(u*u*(3-2*u))))
  else:normals.append([0,0,0])
  if owner>=0:
   distance=min(t.find_nearest(point)[3] for t in intended[owner]);maxgap=max(maxgap,distance)
   if distance>.000811:violations.append({'sample':i,'kind':'contact-gap','distance':distance})
  for p in ([point,(point+points[i+1])*.5] if i<len(points)-1 else [point]):
   for name,tree in trees.items():
    hit,normal,_,distance=tree.find_nearest(p,.002)
    if hit is None:continue
    minimum=min(minimum,distance)
    if distance<.000419:violations.append({'sample':i,'kind':'finite-width','mesh':name,'distance':distance})
 row['normals']=normals;row['wrapSmoothingRevision']=5
 report.append({'frame':row['frame'],'minimum':minimum if minimum<1 else None,'maximumContactGap':maxgap,'violations':violations})
 if row['frame']%60==0:print('SMOOTH_CLEARANCE',row['frame'],minimum,len(violations),flush=True)
failures=[r for r in report if r['violations']]
json.dump({'frames':len(rows),'failures':failures,'rows':report},open(folder+'/clearance-audit.json','w'),indent=2)
if failures:raise RuntimeError(f'Smoothed curve has {len(failures)} failing frames; preview not replaced')
json.dump(rows,open(ROOT+'/qa/star-loading-v2/render-curve.json','w'),separators=(',',':'))
print('SMOOTH_CLEARANCE_PASS',len(rows),flush=True)
