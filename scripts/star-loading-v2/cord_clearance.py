"""Deterministic, baked contact constraints for the spans between finger wraps.

Metres throughout. Authored collars and route order stay fixed. Only free spans
can slide over the evaluated skin/nail surfaces; no runtime physics is added.
"""
import math
from mathutils import Vector
SPAN_POINTS=64
CLEARANCE=.00070  # 0.42 mm cord radius plus a small rendering margin.

def resolve_free_collar(collar,trees):
    # A released loop is still a physical cord while it contracts. The earlier
    # endpoint-only constraints left this now-unowned section free to shrink
    # through the fingertip between release and removal from the route.
    points=[p.copy() for p in collar]
    def project(p):
        q=p.copy()
        for tree in trees.values():
            near,normal,_,distance=tree.find_nearest(q,.015)
            if near is not None:
                signed=(q-near).dot(normal)
                if signed<CLEARANCE:q+=normal*(CLEARANCE-signed)
        return q
    for _ in range(16):
        points=[project(p) for p in points]
        for i in range(len(points)-1):
            mid=(points[i]+points[i+1])*.5;correction=project(mid)-mid
            points[i]+=correction;points[i+1]+=correction
    return points

def resolve_span(a,b,trees,start_tangent=None,end_tangent=None):
    length=(b-a).length;handle=min(.004,length/3)
    c=a+(start_tangent.normalized() if start_tangent is not None and start_tangent.length>1e-8 else (b-a).normalized())*handle
    d=b-(end_tangent.normalized() if end_tangent is not None and end_tangent.length>1e-8 else (b-a).normalized())*handle
    points=[]
    for i in range(SPAN_POINTS+2):
        u=i/(SPAN_POINTS+1);v=1-u
        points.append(a*v**3+c*(3*v*v*u)+d*(3*v*u*u)+b*u**3)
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
    def pin_tangents():
        step=min(.0006,length/(SPAN_POINTS+1))
        if start_tangent is not None and start_tangent.length>1e-8:
            direction=start_tangent.normalized()
            for i in (1,2):points[i]=project(a+direction*(step*i))
        if end_tangent is not None and end_tangent.length>1e-8:
            direction=end_tangent.normalized()
            for i in (1,2):points[-1-i]=project(b-direction*(step*i))
    # Relax curvature between successive contact projections. Both endpoint
    # collars remain pinned to their own actual finger surfaces.
    for iteration in range(32):
        pin_tangents()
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
    pin_tangents()
    return points[1:-1],sorted(touched)

def resolve_sections(sections,axle,trees):
    result={};guides={};names=list(sections)
    for i,name in enumerate(names):
        collar=sections[name];next_point=sections[names[i+1]][0] if i+1<len(names) else Vector(axle)
        after=sections[names[i+1]] if i+1<len(names) else None
        bridge,touched=resolve_span(collar[-1],next_point,trees,collar[-1]-collar[-2] if len(collar)>1 else None,after[1]-after[0] if after and len(after)>1 else None)
        result[name]=collar+bridge
        if touched:guides[name]=touched
    return result,guides
