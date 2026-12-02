"""Measure contact adhesion and finite cord clearance without changing poses."""
import bpy,sys,json,os,math
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
folder=ROOT+'/qa/star-loading-v2'
baseline='--before' in sys.argv
source=folder+('/contact-before-fix/contact-bake' if baseline else '/contact-bake')
source=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--source=')),source)
rows=[r for name in sorted(os.listdir(source)) if name.endswith('.json') for r in json.load(open(source+'/'+name))]
radius=.00042;maximum=.00080;out=[]
for frame,row in enumerate(rows):
    motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False)
    trees=motion.anatomy_route.LAST_TREES;contacts=[]
    for name,points in row['sections'].items():
        if name in row['free']:continue
        definition=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
        _,side,finger,part,fraction=definition
        hand='Right' if side=='R' else 'Left'
        intended=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],trees[hand+'_Nail_'+finger]]
        points=[Vector(p) for p in points[:-64]]
        gaps=[]
        for p in points:
            distance=min(tree.find_nearest(p)[3] for tree in intended)
            gaps.append(distance)
        contacts.append({'id':name,'minimum':min(gaps),'maximum':max(gaps),
                         'floatingSamples':sum(d>maximum for d in gaps),
                         'clippingSamples':sum(d<radius-1e-6 for d in gaps)})
    out.append({'frame':frame,'time':row['time'],'contacts':contacts})
    if frame%60==0:print('CONTACT',frame,flush=True)
report={'frames':len(out),'radiusMetres':radius,'maximumCentrelineGapMetres':maximum,
        'floatingFrames':[r['frame'] for r in out if any(c['floatingSamples'] for c in r['contacts'])],
        'clippingFrames':[r['frame'] for r in out if any(c['clippingSamples'] for c in r['contacts'])],
        'rows':out}
path=folder+('/contact-before-fix/adhesion-audit.json' if baseline else '/contact-adhesion-audit.json')
path=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--out=')),path)
json.dump(report,open(path,'w'),indent=2)
print('CONTACT_RESULT',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)
