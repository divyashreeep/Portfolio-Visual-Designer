"""Fair only finger-adjacent cord; preserve all authored transforms and routing.

Input is the V4 checkpoint, never the previous smoothing result. Each fairing
step is projected back outside evaluated skin/nails and onto the intended
finger's contact band. The axle, free spans away from hands and contact order
are unchanged. Metres throughout.
"""
import bpy, sys, json, math, os
from mathutils import Vector
ROOT='C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
sys.path[:0]=[ROOT+'/scripts/star-loading-v2',ROOT+'/scripts/star-loading']
import v2_motion as motion
bpy.context.window.scene=bpy.data.scenes['Star_Loading_Working']
folder=ROOT+'/qa/string-contact-v5'
rows=json.load(open(folder+'/before/render-curve.json'))
selected=next((a.split('=')[1] for a in sys.argv if a.startswith('--frames=')),None)
indices=list(map(int,selected.split(','))) if selected else range(len(rows))
ORDER=['P','B','E','C','A','D']; GAP=.00054
report=[]
def angles(points,mask):
    result=[]
    for i in range(1,len(points)-1):
        if not mask[i]:continue
        a=points[i]-points[i-1];b=points[i+1]-points[i]
        if min(a.length,b.length)>.00008:
            result.append(math.degrees(a.angle(b)))
    result.sort()
    return {'maximum':max(result,default=0),'over45':sum(a>45 for a in result),'p95':result[int(.95*(len(result)-1))] if result else 0}
for frame in indices:
    row=rows[frame];motion.seek(row['time']);motion.anatomy_route.refresh(route=[],write=False)
    named_trees=list(motion.anatomy_route.LAST_TREES.items());trees=[t for _,t in named_trees];owners=row['owners']
    original=[Vector(p) for p in row['points']];points=[p.copy() for p in original];count=len(points)
    intended={}
    for owner,name in enumerate(ORDER):
        _,side,finger,_,_=next(d for d in motion.anatomy_route.DEFINITIONS if d[0]==name)
        intended[owner]=[motion.anatomy_route.FINGER_SURFACES[(side,finger)],motion.anatomy_route.LAST_TREES[('Right' if side=='R' else 'Left')+'_Nail_'+finger]]
    # A compact surface neighbourhood covers both collars and their tangential
    # approach/exit. Distant tensioned spans retain their approved coordinates.
    mask=[False]*count
    for i,p in enumerate(original[:-1]):
        mask[i]=1.4<=row['time']<6.1 and owners[i]<0 and any(t.find_nearest(p,.006)[0] is not None for t in trees)
    mask[0]=mask[-1]=False
    before=angles(points,mask)
    def project(p,owner,reference):
        q=p.copy()
        for _ in range(2):
            for name,tree in named_trees:
                hit,normal,_,distance=tree.find_nearest(q,.002)
                if hit is not None:
                    # A nail is a thin open shell, with a back face as well as
                    # a front face. Keep its offset on the side occupied by
                    # the existing cord instead of flipping between normals.
                    if '_Nail_' in name and normal.dot(reference-hit)<0:normal=-normal
                    signed=(q-hit).dot(normal)
                    if signed<GAP:q+=normal*(GAP-signed)
            if owner>=0:
                hit,normal,_,distance=min((t.find_nearest(q) for t in intended[owner]),key=lambda r:r[3])
                if distance>.00086:q=hit+(q-hit).normalized()*.00076
        return q
    for iteration in range(32):
        following=[p.copy() for p in points]
        for i in range(1,count-1):
            if not mask[i]:continue
            # Arc-length weighted fairing avoids pulling unevenly sampled
            # collar vertices towards a short edge. Wider shoulders distribute
            # the turn instead of creating a pinched contact at one sample.
            left=(points[i]-points[i-1]).length;right=(points[i+1]-points[i]).length
            chord=points[i-1].lerp(points[i+1],left/max(left+right,1e-12))
            target=points[i].lerp(chord,.48)
            delta=target-original[i];limit=.0013 if owners[i]>=0 else .003
            if delta.length>limit:target=original[i]+delta.normalized()*limit
            following[i]=project(target,owners[i],original[i])
        points=following
    # Re-apply finite-width constraints to vertices AND the connecting chords.
    for iteration in range(16):
        changed=False
        for i in range(1,count-1):
            if mask[i]:points[i]=project(points[i],owners[i],original[i])
        for i in range(count-1):
            if not(mask[i] or mask[i+1]):continue
            middle=(points[i]+points[i+1])*.5
            owner=owners[i] if owners[i]==owners[i+1] else -1
            correction=project(middle,owner,(original[i]+original[i+1])*.5)-middle
            if correction.length<1e-8:continue
            changed=True
            if i==0 or not mask[i]:points[i+1]+=correction*2
            elif i+1==count-1 or not mask[i+1]:points[i]+=correction*2
            else:points[i]+=correction;points[i+1]+=correction
        if not changed:break
    row['points']=[list(p) for p in points];row.pop('normals',None)
    length=sum((a-b).length for a,b in zip(points,points[1:]))
    if length>1.02:raise RuntimeError(f'Cord budget conflict at frame {frame}: {length}')
    report.append({'frame':frame,'time':row['time'],'before':before,'after':angles(points,mask),'maxMovement':max((p-q).length for p,q in zip(points,original)),'length':length,'changedSamples':sum(mask)})
    if frame%30==0 or selected:print('WRAP_FAIRING',json.dumps(report[-1]),flush=True)
target=folder+('/prototype-curve.json' if selected else '/smoothed-curve.json')
json.dump(rows,open(target,'w'),separators=(',',':'))
json.dump({'frames':len(report),'rows':report},open(folder+('/prototype-report.json' if selected else '/smoothing-report.json'),'w'),indent=2)
print('SMOOTH_WRAPS_COMPLETE',target,flush=True)
