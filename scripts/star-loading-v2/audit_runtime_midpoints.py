import bpy,sys,json
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as m
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];rows=[]
targeted='--targeted' in sys.argv
times=[r['time'] for r in json.load(open(ROOT+'/qa/star-loading-v2/runtime-midpoint-audit.json'))['failures']] if targeted else None
samples=json.load(open(ROOT+'/qa/star-loading-v2/runtime-midpoint-cord.json'))
range_arg=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--range=')),None)
if range_arg:
 start,end=map(int,range_arg.split(':'))
 rows=[r for r in json.load(open(ROOT+'/qa/star-loading-v2/runtime-midpoint-audit.json'))['failures'] if not start<=round(r['time']*60-.5)<=end]
for i,row in enumerate(samples):
 if range_arg and not start<=i<=end:continue
 if times is not None and row['time'] not in times:continue
 m.seek(row.get('poseTime',row['time']));m.anatomy_route.refresh(route=[],write=False);points=[Vector(p) for p in row['points']];hits=[]
 for name,tree in m.anatomy_route.LAST_TREES.items():
  for k,(a,b) in enumerate(zip(points,points[1:])):
   v=b-a
   if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append([name,k])
 if targeted:
  variants={}
  for key in ['raw','high']:
   ps=[Vector(p) for p in row[key]];found=[]
   for name,tree in m.anatomy_route.LAST_TREES.items():
    for k,(a,b) in enumerate(zip(ps,ps[1:])):
     v=b-a
     if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:found.append([name,k])
   variants[key]=found
  rows.append({'time':row['time'],'hits':hits,**variants})
 elif hits:rows.append({'time':row['time'],'hits':hits})
 if i%60==0:print('MIDPOINT',i,'failed',len(rows),flush=True)
target='runtime-midpoint-study.json' if targeted else 'runtime-midpoint-audit.json'
json.dump({'samples':len(times) if targeted else len(samples),'rendererSamplesPerCord':len(samples[0]['points']),'sampling':'One authored 60 Hz state shared by hands, axle and cord; includes rendered slack and axle-gap correction','failures':rows},open(ROOT+'/qa/star-loading-v2/'+target,'w'),indent=2);print('MIDPOINT_RESULT',json.dumps(rows),flush=True)
