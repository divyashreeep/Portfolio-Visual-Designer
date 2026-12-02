import bpy,sys,json,os,math
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya';sys.path.insert(0,ROOT+'/scripts/star-loading');sys.path.insert(0,ROOT+'/scripts/star-loading-v2')
import v2_motion as motion
scene=bpy.data.scenes['Star_Loading_Working'];bpy.context.window.scene=scene
rows=[];bake=[];folder=ROOT+'/qa/star-loading-v2/contact-bake';os.makedirs(folder,exist_ok=True)
range_arg=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('--range=')),None)
start,end=(int(v) for v in range_arg.split(':')) if range_arg else (0,366)
if range_arg:
 rows=json.load(open(ROOT+'/qa/star-loading-v2/full-motion-audit.json'))['rows']
 bake=[r for name in sorted(os.listdir(folder)) if name.endswith('.json') for r in json.load(open(folder+'/'+name))]
 assert len(rows)==len(bake)==367,'A partial recheck requires a complete preceding audit'
for frame in range(start,end+1):
 t=frame/60;d=motion.evaluate(t);hits=[];trees=motion.anatomy_route.LAST_TREES
 for name,tree in trees.items():
  for i,(a,b) in enumerate(zip(d['points'],d['points'][1:])):
   v=b-a
   if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append([name,i])
 row={'frame':frame,'time':t,'hits':hits,'overlap':len(trees['Right_Hand_Skin'].overlap(trees['Left_Hand_Skin'])),'visibleLength':d['visibleLength']}
 data={k:d[k] for k in ['time','route','free','axle','spin','visibleLength','woundReserve','temporaryContacts']};data['sections']={n:[list(p) for p in pts] for n,pts in d['sections'].items()};data['bones']={n:[list(r) for r in motion.bone_matrix(n)] for n in d['sections']}
 if range_arg:rows[frame]=row;bake[frame]=data
 else:rows.append(row);bake.append(data)
 if frame%30==0 or frame==end:
  failures=[r for r in rows if r['hits'] or r['overlap']]
  json.dump({'frame':frame,'total':367,'failedFrames':len(failures),'latestFailures':failures[-5:]},open(ROOT+'/qa/star-loading-v2/full-motion-progress.json','w'),indent=2)
  print('AUDIT_PROGRESS',frame,'failures',len(failures),flush=True)
maxLength=max(r['visibleLength'] for r in rows);cord=max(1.,math.ceil((maxLength+.08)*100)/100)
reference=ROOT+'/qa/string-contact-v4/before-exports/star-contacts.json'
if os.path.isfile(reference):
 cord=json.load(open(reference))['totalCordLength']
 if maxLength>cord:raise RuntimeError(f'CONTACT/LENGTH CONFLICT: route requires {maxLength:.6f} m, preserved cord budget is {cord:.6f} m; no stretch or longer cord exported')
for row in bake:row['woundReserve']=cord-row['visibleLength']
for begin in range(0,367,60):json.dump(bake[begin:begin+60],open(folder+f'/{begin:04d}.json','w'),separators=(',',':'))
failures=[r for r in rows if r['hits'] or r['overlap']]
json.dump({'frames':367,'failures':failures,'rows':rows,'totalCordLength':cord,'maximumVisibleLength':maxLength,'minimumReserve':cord-maxLength},open(ROOT+'/qa/star-loading-v2/full-motion-audit.json','w'),indent=2)
print('FULL_RESULT',json.dumps({'failedFrames':len(failures),'totalCordLength':cord,'maximumVisibleLength':maxLength,'times':[r['time'] for r in failures]}),flush=True)
