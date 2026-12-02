"""Small monotonic curvature improvements on seated contact arcs only."""
import bpy,sys,json,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
folder=ROOT+'/qa/string-contact-v5';subset=next((a.split('=')[1] for a in sys.argv if a.startswith('--frames=')),None)
source=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--source=')),None)
rows=json.load(open(source or folder+('/prototype-curve.json' if subset else '/smoothed-curve.json')));indices=list(map(int,subset.split(','))) if subset else range(len(rows));report=[]
order=['P','B','E','C','A','D'];GAP=.00054
iterations=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--iterations=')),12))
for frame in indices:
 row=rows[frame];motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False)
 points=[Vector(p) for p in row['points']];original=[p.copy() for p in points];owners=row['owners'];trees=list(motion.anatomy_route.LAST_TREES.items());intended={}
 for owner,name in enumerate(order):
  _,side,finger,_,_=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
  intended[owner]=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],motion.anatomy_route.LAST_TREES[('Right' if side=='R' else 'Left')+'_Nail_'+finger]]
 def energy(i,candidate):
  def p(k):return candidate if k==i else points[k]
  total=0
  for k in range(max(1,i-1),min(len(points)-1,i+2)):
   a=p(k)-p(k-1);b=p(k+1)-p(k)
   if min(a.length,b.length)>1e-7:total+=a.angle(b)**2
  return total
 def safe(p,owner):
  for name,tree in trees:
   hit,normal,_,distance=tree.find_nearest(p,.0012)
   if hit is None:continue
   if '_Nail_' in name:
    if distance<GAP-1e-7:return False
   elif (p-hit).dot(normal)<GAP-1e-7:return False
  return owner<0 or min(t.find_nearest(p)[3] for t in intended[owner])<.00081
 accepted=0
 for iteration in range(iterations):
  for i in range(1,len(points)-1):
   owner=owners[i]
   if not 1.4<=row['time']<6.1:continue
   if owner<0 and not any(t.find_nearest(points[i],.012)[0] is not None for _,t in trees):continue
   old=energy(i,points[i]);target=points[i].lerp((points[i-1]+points[i+1])*.5,.35)
   # Search a small outward normal offset as well as tangential fairing.
   # Candidate acceptance is monotonic; a mesh-edge normal cannot introduce
   # a larger corner or lift an already seated wrap away from its finger.
   contact_trees=intended[owner] if owner>=0 else [t for _,t in trees]
   hit,normal,_,distance=min((t.find_nearest(points[i]) for t in contact_trees),key=lambda r:r[3]);normal=(points[i]-hit).normalized()
   offsets=(0,.00006,.00012,.00018) if owner>=0 else (0,.00006,.00012,.00018,.0003,.00045,.00065)
   candidates=[target+normal*extra for extra in offsets]
   best=None
   for candidate in candidates:
    if (candidate-original[i]).length>(.0005 if owner>=0 else .0025):continue
    value=energy(i,candidate)
    if value>=old-1e-7 or not safe(candidate,owner):continue
    left_owner=owner if owner==owners[i-1] else -1;right_owner=owner if owner==owners[i+1] else -1
    if not safe((candidate+points[i-1])*.5,left_owner) or not safe((candidate+points[i+1])*.5,right_owner):continue
    old=value;best=candidate
   if best is not None:points[i]=best;accepted+=1
 row['points']=[list(p) for p in points];row.pop('normals',None)
 report.append({'frame':frame,'acceptedImprovements':accepted,'maxMovement':max((a-b).length for a,b in zip(points,original))})
 if frame%30==0 or subset:print('FAIR_CONTACT',json.dumps(report[-1]),flush=True)
target=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')),folder+('/prototype-final.json' if subset else '/final-curve.json'))
json.dump(rows,open(target,'w'),separators=(',',':'))
json.dump(report,open(target+'.report.json','w'),indent=2)
