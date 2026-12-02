"""Finite cord-width spot checks, supplementing the complete centreline audit."""
import bpy,sys,json,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as m
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working'];folder=ROOT+'/qa/star-loading-v2'
source=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--source=')),folder+'/runtime-midpoint-cord.json')
data=json.load(open(source));targets=[.6,.75,1.15,1.4,2,2.25,2.65,2.95,3.3,3.4,3.6,3.75,4.1,4.35,4.65,4.75,4.94,5.12,5.3,5.48,5.7,5.84,6.0]
targets += [r['time'] for r in json.load(open(folder+'/runtime-midpoint-study.json'))['failures']]
indices=list(range(len(data))) if '--all' in sys.argv else sorted(set(min(range(len(data)),key=lambda k:abs(data[k]['time']-t)) for t in targets));out=[]
range_arg=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--range=')),None)
if range_arg:
 start,end=map(int,range_arg.split(':'));indices=[i for i in indices if start<=i<=end]
 previous=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')),folder+'/cord-radius-all-frames.json')
 out=[r for r in json.load(open(previous))['rows'] if not start<=r['frame']<=end]
selection=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--frames=')),None)
if selection:
 selected=set(map(int,selection.split(',')));indices=[i for i in indices if i in selected]
 previous=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')),folder+'/cord-radius-all-frames.json')
 out=[r for r in json.load(open(previous))['rows'] if r['frame'] not in selected]
for index in indices:
 row=data[index];m.seek(row['poseTime']);m.anatomy_route.refresh(route=[],write=False);points=[Vector(p) for p in row['points']];minimum=math.inf;worst=None
 for i,p in enumerate(points):
  for candidate in ([p,p.lerp(points[i+1],.5)] if i<len(points)-1 else [p]):
   for name,tree in m.anatomy_route.LAST_TREES.items():
    hit,normal,face,distance=tree.find_nearest(candidate,.003)
    if hit is not None and distance<minimum:minimum=distance;worst={'mesh':name,'sample':i}
 penetrations=[]
 if '--segments' in sys.argv:
  for i,(a,b) in enumerate(zip(points,points[1:])):
   delta=b-a
   if delta.length<1e-7:continue
   for name,tree in m.anatomy_route.LAST_TREES.items():
    if tree.ray_cast(a,delta.normalized(),delta.length)[0] is not None:penetrations.append([name,i])
 out.append({'frame':index,'time':row['poseTime'],'radius':row.get('radius',.00042),'clearance':minimum if math.isfinite(minimum) else None,'worst':worst,'penetrations':penetrations})
 if '--all' not in sys.argv or index%60==0:print('RADIUS',row['poseTime'],minimum,flush=True)
report={'poses':len(out),'minimumCentrelineClearance':min(r['clearance'] for r in out if r['clearance'] is not None),'belowActualRadius':[r for r in out if r['clearance'] is not None and r['clearance']<r.get('radius',.00042)-1e-6],'rows':out}
report['rows'].sort(key=lambda r:r['frame'])
if '--segments' in sys.argv:report['penetratingFrames']=[r['frame'] for r in out if r.get('penetrations')]
target=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')),folder+('/cord-radius-all-frames.json' if '--all' in sys.argv else '/cord-radius-audit.json'))
json.dump(report,open(target,'w'),indent=2);print('RADIUS_RESULT',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
