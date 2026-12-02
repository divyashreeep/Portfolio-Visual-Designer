"""Constrain the actual sampled cord, then retain local finger ownership."""
import bpy,sys,json,glob,os,math,struct,hashlib
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
folder=ROOT+'/qa/star-loading-v2';files=sorted(glob.glob(folder+'/contact-bake/*.json'));rows=[r for path in files for r in json.load(open(path))];source_sha=hashlib.sha256(b''.join(open(path,'rb').read() for path in files)).hexdigest()
COUNT=1280;GAP=.00054;ORDER=['P','B','E','C','A','D'];result=[];report=[];binary=bytearray()
for frame,row in enumerate(rows):
 motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False);trees=list(motion.anatomy_route.LAST_TREES.values())
 raw=[];owned=[]
 for name,section in row['sections'].items():
  collar=len(section)-64
  raw.extend(Vector(p) for p in section);owned.extend([ORDER.index(name) if name not in row['free'] and k<collar else -1 for k in range(len(section))])
 raw.append(Vector(row['axle']));owned.append(-1);distances=[0.]
 for a,b in zip(raw,raw[1:]):distances.append(distances[-1]+(b-a).length)
 points=[];owners=[];k=1
 for i in range(COUNT+1):
  d=distances[-1]*i/COUNT
  while k<len(raw)-1 and distances[k]<d:k+=1
  u=(d-distances[k-1])/max(distances[k]-distances[k-1],1e-12)
  points.append(raw[k-1].lerp(raw[k],u));owners.append(owned[k] if owned[k]==owned[k-1] else -1)
 original=[p.copy() for p in points]
 intended={}
 for owner,name in enumerate(ORDER):
  _,side,finger,_,_=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
  intended[owner]=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],motion.anatomy_route.LAST_TREES[('Right' if side=='R' else 'Left')+'_Nail_'+finger]]
 def project(p,owner=-1):
  q=p.copy()
  for tree in trees:
   near,normal,_,distance=tree.find_nearest(q,.0012)
   if near is None:continue
   signed=(q-near).dot(normal)
   if signed<GAP:q+=normal*(GAP-signed)
  if owner>=0:
   near,normal,_,distance=min((tree.find_nearest(q) for tree in intended[owner]),key=lambda r:r[3])
   if distance>.00076:q=near+(q-near).normalized()*.00065
  return q
 active=set(range(COUNT))
 for iteration in range(12):
  changed=set()
  for i in sorted(active):
   q=project(points[i],owners[i]);delta=(q-points[i]).length
   if delta>1e-8:points[i]=q;changed.update(range(max(0,i-2),min(COUNT,i+3)))
  for i in sorted(active):
   mid=(points[i]+points[i+1])*.5;owner=owners[i] if owners[i]==owners[i+1] else -1;correction=project(mid,owner)-mid
   if correction.length<1e-8:continue
   points[i]+=correction
   if i+1<COUNT:points[i+1]+=correction
   else:points[i]+=correction
   changed.update(range(max(0,i-2),min(COUNT,i+3)))
  if not changed:break
  active=changed
 maximum=max((a-b).length for a,b in zip(points,original));length=sum((a-b).length for a,b in zip(points,points[1:]))
 if length>1.02:raise RuntimeError(f'CORD LENGTH CONFLICT at {frame}: {length} exceeds preserved 1.02 m')
 matrices={name:motion.bone_matrix(name).inverted() for name in ORDER}
 for point,owner in zip(points,owners):
  if owner>=0:point_local=matrices[ORDER[owner]]@point
  else:point_local=point
  # Stored in Blender axes; renderer converts once while loading the packet.
  binary.extend(struct.pack('<ffff',*point_local,float(owner)))
 result.append({'frame':frame,'time':row['time'],'points':[list(p) for p in points],'owners':owners})
 report.append({'frame':frame,'maxCorrection':maximum,'visibleLength':length,'iterations':iteration+1})
 if frame%30==0:print('RENDER_CONSTRAINT',frame,maximum,flush=True)
json.dump(result,open(folder+'/render-curve.json','w'),separators=(',',':'))
open(folder+'/exports/star-render-curve.bin','wb').write(binary)
json.dump({'sourceSHA256':source_sha,'frames':len(rows),'count':COUNT+1,'components':4,'coordinateSpace':'Blender bone-local for owner>=0, Blender world otherwise','gap':GAP,'rows':report},open(ROOT+'/qa/string-contact-v4/render-constraint-report.json','w'),indent=2)
print('RENDER_CURVE_COMPLETE',len(binary),max(r['maxCorrection'] for r in report),flush=True)
