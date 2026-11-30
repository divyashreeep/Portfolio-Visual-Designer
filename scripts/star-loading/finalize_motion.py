"""Incremental final source audit and contact bake on Blender's own UI timer.

No background thread accesses bpy. Each tick evaluates one authored frame,
reuses its evaluated surface BVHs, checks the continuous cord, then yields.
"""
import bpy,json,os,traceback
import anatomy_route,trick_motion,export_hands
ROOT=trick_motion.ROOT
JOB=None

def start():
    global JOB
    if JOB and JOB['status']=='running':raise RuntimeError('Source audit already running')
    JOB={'status':'running','frame':0,'total':367,'rows':[],'audit':[]}
    os.makedirs(ROOT+'/qa/star-loading/contact-bake',exist_ok=True)
    def report():
        failures=[r for r in JOB['audit'] if r['hits'] or r['overlap'] or r['reserve']<0]
        row={k:JOB[k] for k in ['status','frame','total']};row['failures']=failures
        with open(ROOT+'/qa/star-loading/final-motion-progress.json','w') as f:json.dump(row,f)
    def tick():
        try:
            i=JOB['frame'];d=trick_motion.evaluate(i/60)
            row={k:d[k] for k in ['time','route','free','axle','spin','visibleLength','woundReserve']}
            row['sections']={n:[list(p) for p in pts] for n,pts in d['sections'].items()}
            row['bones']={n:[list(r) for r in trick_motion.bone_matrix(n)] for n in d['sections']}
            JOB['rows'].append(row);hits=[];trees=anatomy_route.LAST_TREES
            for name,tree in trees.items():
                for index,(a,b) in enumerate(zip(d['points'],d['points'][1:])):
                    v=b-a
                    if v.length>1e-5 and tree.ray_cast(a,v.normalized(),v.length)[0] is not None:hits.append([name,index])
            overlap=len(trees['Right_Hand_Skin'].overlap(trees['Left_Hand_Skin']))
            JOB['audit'].append({'frame':i,'time':i/60,'hits':hits,'overlap':overlap,'reserve':d['woundReserve']})
            JOB['frame']+=1
            if JOB['frame']%60==0 or JOB['frame']==367:
                first=i//60*60
                with open(ROOT+f'/qa/star-loading/contact-bake/{first:04d}.json','w') as f:json.dump(JOB['rows'][first:i+1],f,separators=(',',':'))
                report()
            if JOB['frame']<367:return .01
            with open(ROOT+'/qa/star-loading/final-motion-audit.json','w') as f:json.dump(JOB['audit'],f,indent=2)
            failures=[r for r in JOB['audit'] if r['hits'] or r['overlap'] or r['reserve']<0]
            if failures:JOB['status']='needs-correction'
            else:
                trick_motion.evaluate(4.1)
                version=3
                while os.path.exists(ROOT+f'/blender/star-loading/star-motion-validated-v{version}.blend'):version+=1
                bpy.ops.wm.save_as_mainfile(filepath=ROOT+f'/blender/star-loading/star-motion-validated-v{version}.blend')
                export_hands.run();JOB['status']='source-validated-exported'
            report();print('Star final audit:',JOB['status']);return None
        except Exception:
            JOB['status']='error';JOB['error']=traceback.format_exc()
            with open(ROOT+'/qa/star-loading/final-motion-error.txt','w') as f:f.write(JOB['error'])
            report();return None
    report();bpy.app.timers.register(tick,first_interval=.1)
    print('Started 367-frame source audit and contact bake')
