"""Bake evaluated surface collars, retaining bone ownership for runtime routing."""
import bpy,json,os
import trick_motion,anatomy_route
ROOT=trick_motion.ROOT

def batch(start,end):
    rows=[]
    for index in range(start,end+1):
        d=trick_motion.evaluate(index/60)
        row={k:d[k] for k in ['time','route','free','axle','spin','visibleLength','woundReserve']}
        row['sections']={n:[list(p) for p in points] for n,points in d['sections'].items()}
        row['bones']={n:[list(r) for r in trick_motion.bone_matrix(n)] for n in d['sections']}
        rows.append(row)
    out=ROOT+'/qa/star-loading/contact-bake';os.makedirs(out,exist_ok=True)
    with open(out+f'/{start:04d}.json','w') as f:json.dump(rows,f,separators=(',',':'))
    print(json.dumps({'start':start,'end':end,'frames':len(rows),'minReserve':min(r['woundReserve'] for r in rows)}))
