"""Round residual free contact shoulders as coupled cubic curves, not vertices."""
import bpy,sys,json,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];folder=ROOT+'/qa/string-contact-v5'
rows=json.load(open(folder+'/final-refined-curve.json'));report=[]
selected=next((a.split('=')[1] for a in sys.argv if a.startswith('--frames=')),None)
indices=list(map(int,selected.split(','))) if selected else range(84,366)
def turns(ps):
 result=[]
 for i in range(1,len(ps)-1):
  a=ps[i]-ps[i-1];b=ps[i+1]-ps[i]
  if min(a.length,b.length)>.00008:result.append((math.degrees(a.angle(b)),i))
 return result
for frame in indices:
 row=rows[frame];points=[Vector(p) for p in row['points']];candidates=sorted((a,i) for a,i in turns(points) if a>35 and row['owners'][i]<0)
 if not candidates:continue
 motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False);trees=motion.anatomy_route.LAST_TREES;accepted=[]
 def safe(p):
  for name,tree in trees.items():
   hit,normal,_,d=tree.find_nearest(p,.001)
   if hit is None:continue
   if d<.00054-1e-7 or ('_Nail_' not in name and (p-hit).dot(normal)<0):return False
  return True
 for angle,i in reversed(candidates):
  a=i;b=i;left=right=0.
  while a>1 and left<.0018 and row['owners'][a-1]<0:left+=(points[a]-points[a-1]).length;a-=1
  while b<len(points)-2 and right<.0018 and row['owners'][b+1]<0:right+=(points[b+1]-points[b]).length;b+=1
  if i-a<2 or b-i<2:continue
  original=points[a:b+1];old=max((v for v,_ in turns(points[a-1:b+2])),default=0)
  start,end=points[a],points[b];incoming=(start-points[a-1]).normalized();outgoing=(points[b+1]-end).normalized()
  handle=min((left+right)/3,.0016);c=start+incoming*handle;d=end-outgoing*handle
  outside=points[i]-(start+end)*.5
  if outside.length<1e-8:continue
  outside.normalize();distances=[0.]
  for p,q in zip(original,original[1:]):distances.append(distances[-1]+(q-p).length)
  best=None;best_angle=old
  for lift in (0,.00015,.0003,.0005,.00075):
   curve=[]
   for distance in distances:
    u=distance/max(distances[-1],1e-12);v=1-u
    curve.append(start*v**3+c*(3*v*v*u)+d*(3*v*u*u)+end*u**3+outside*(lift*math.sin(math.pi*u)**2))
   if not all(safe(p) for p in curve):continue
   if not all(safe((p+q)*.5) for p,q in zip(curve,curve[1:])):continue
   maximum=max((v for v,_ in turns([points[a-1]]+curve+[points[b+1]])),default=0)
   if maximum<best_angle:best=curve;best_angle=maximum
  if best is not None:points[a:b+1]=best;accepted.append({'sample':i,'before':old,'after':best_angle})
 row['points']=[list(p) for p in points];row.pop('normals',None)
 if accepted:report.append({'frame':frame,'fillets':accepted});print('CONTACT_FILLET',json.dumps(report[-1]),flush=True)
target=folder+('/fillet-prototype.json' if selected else '/final-refined-curve.json')
json.dump(rows,open(target,'w'),separators=(',',':'));json.dump(report,open(folder+'/fillet-report.json','w'),indent=2)
