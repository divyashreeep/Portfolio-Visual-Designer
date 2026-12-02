"""Deterministic, baked contact constraints for the spans between finger wraps.

Metres throughout. Authored collars and route order stay fixed. Only free spans
can slide over the evaluated skin/nail surfaces; no runtime physics is added.
"""
import math
from mathutils import Vector
SPAN_POINTS=64
CLEARANCE=.00070  # 0.42 mm cord radius plus a small rendering margin.

def resolve_span(a,b,trees):
    points=[a.lerp(b,i/(SPAN_POINTS+1)) for i in range(SPAN_POINTS+2)]
    touched=set()
    def project(p):
        q=p.copy()
        for name,tree in trees.items():
            near,normal,face,distance=tree.find_nearest(q,.025)
            if near is None:continue
            signed=(q-near).dot(normal)
            if signed<CLEARANCE:
                q+=normal*(CLEARANCE-signed);touched.add(name)
        return q
    # Relax curvature between successive contact projections. Both endpoint
    # collars remain pinned to their own actual finger surfaces.
    for iteration in range(32):
        moved=0.
        for i in range(1,len(points)-1):
            target=points[i].lerp((points[i-1]+points[i+1])*.5,.25)
            value=project(target);moved=max(moved,(value-points[i]).length);points[i]=value
        # A clear vertex pair can still graze the skin between its endpoints.
        # Constrain the segment midpoint as well, distributing its correction
        # between the free vertices while both finger collars stay pinned.
        for i in range(len(points)-1):
            middle=(points[i]+points[i+1])*.5;delta=project(middle)-middle
            if delta.length_squared<1e-16:continue
            moved=max(moved,delta.length)
            if i==0:points[i+1]+=delta*2
            elif i==len(points)-2:points[i]+=delta*2
            else:points[i]+=delta;points[i+1]+=delta
        if moved<1e-7:break
    return points[1:-1],sorted(touched)

def resolve_sections(sections,axle,trees):
    result={};guides={};names=list(sections)
    for i,name in enumerate(names):
        collar=sections[name];next_point=sections[names[i+1]][0] if i+1<len(names) else Vector(axle)
        bridge,touched=resolve_span(collar[-1],next_point,trees)
        result[name]=collar+bridge
        if touched:guides[name]=touched
    return result,guides
