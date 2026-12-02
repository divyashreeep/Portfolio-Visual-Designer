"""Update the existing ordered cord from current bone/surface transforms."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROUTE=['P','B','E','C','A','D']
LAST_TREES={}
DEFINITIONS=[('P','R','Middle','Middle',.95),('D','R','Middle','Distal',.55),
             ('B','L','Index','Distal',.64),('E','R','Ring','Distal',.64),
             ('C','L','Thumb','Distal',.64),('A','R','Thumb','Distal',.64)]

_SURFACE_CACHE={}
CONTACT_CLEARANCE=.00070
def _surfaces():
    # The rig is the sole owner of deformation. Contact fractions and collar
    # winding do not change skinning, so reuse BVHs within the same evaluated
    # pose; retain only one pose to keep memory bounded.
    rigs=[bpy.data.objects['ARM_'+side+'_Hand'] for side in ['Right','Left']]
    key=tuple(v for rig in rigs for matrix in [rig.matrix_world]+[b.matrix for b in rig.pose.bones] for row in matrix for v in row)
    if _SURFACE_CACHE.get('key')==key:return _SURFACE_CACHE['trees'],_SURFACE_CACHE['nails']
    deps=bpy.context.evaluated_depsgraph_get()
    trees={};nails={}
    for side in ['R','L']:
        ob=bpy.data.objects[('Right' if side=='R' else 'Left')+'_Hand_Skin']
        ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
        trees[side]=BVHTree.FromPolygons([ob.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons])
        ev.to_mesh_clear()
        for finger in ['Thumb','Index','Middle','Ring','Pinky']:
            nail=bpy.data.objects[('Right' if side=='R' else 'Left')+'_Nail_'+finger]
            ev=nail.evaluated_get(deps);mesh=ev.to_mesh()
            nails[(side,finger)]=BVHTree.FromPolygons([nail.matrix_world@v.co for v in mesh.vertices],[list(p.vertices) for p in mesh.polygons])
            ev.to_mesh_clear()
    _SURFACE_CACHE.update(key=key,trees=trees,nails=nails)
    return trees,nails

def refresh(axle=None,route=None,touch=None,write=True,wraps=None,fractions=None,free=None,sections_out=None,contact_positions=None,exit_angles=None,angle_offsets=None,angles_out=None):
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    curve=bpy.data.curves['Star_Static_Route']
    if axle is None:axle=Vector(curve.splines[0].points[-1].co[:3])
    else:axle=Vector(axle)
    route=ROUTE if route is None else route
    trees,nails=_surfaces()
    LAST_TREES.clear()
    LAST_TREES.update({('Right' if side=='R' else 'Left')+'_Hand_Skin':tree for side,tree in trees.items()})
    LAST_TREES.update({('Right' if side=='R' else 'Left')+'_Nail_'+finger:tree for (side,finger),tree in nails.items()})
    contacts={}
    for name,side,finger,part,fraction in DEFINITIONS:
        if fractions and name in fractions:fraction=fractions[name]
        rig=bpy.data.objects['ARM_'+('Right' if side=='R' else 'Left')+'_Hand']
        bone=rig.pose.bones[f'{finger}_{part}.{side}']
        center=rig.matrix_world@bone.head.lerp(bone.tail,fraction)
        axis=(rig.matrix_world.to_3x3()@(bone.tail-bone.head)).normalized()
        if contact_positions and name in contact_positions:
            center,axis=contact_positions[name]
        front=Vector((0,-1,0));front=(front-axis*front.dot(axis)).normalized()
        across=axis.cross(front).normalized()
        contacts[name]=(center,front,across,side,finger)
        marker=bpy.data.objects.get('QA_Contact_'+name)
        if marker:marker.location=center
    free_lookup={}
    if free:
        for name,state in free.items():
            if name not in contacts:continue
            c=contacts[name]
            contacts[name]=(Vector(state['center']),Vector(state['front']),Vector(state['across']),c[3],c[4])
            free_lookup[id(contacts[name])]=state
    def collar(c,angle):
        center,front,across,side,finger=c
        radial=front*math.cos(angle)+across*math.sin(angle)
        if id(c) in free_lookup:
            state=free_lookup[id(c)]
            return center+radial*state['radius']*(1-state['blend'])
        hit,normal,face,distance=trees[side].ray_cast(center,radial,.018)
        nail_hit,nail_normal,nail_face,nail_distance=nails[(side,finger)].ray_cast(center,radial,.018)
        if nail_hit is not None and (hit is None or nail_distance>distance):
            hit,normal=nail_hit,nail_normal
        if hit is None:
            # During a fingertip slide the bone-axis plane can leave the mesh.
            # A fixed fallback radius produced a floating ring beyond the tip.
            # Keep the contact on the actual fingertip until its release state
            # explicitly transfers ownership to the free cord.
            seed=center+radial*.005
            candidates=[tree.find_nearest(seed) for tree in (trees[side],nails[(side,finger)])]
            hit,normal,_,_=min((r for r in candidates if r[0] is not None),key=lambda r:r[3])
        # Start outside the radial silhouette, then adhere to the closest
        # visible skin/nail surface. Nail back-face normals are not reliable
        # outward normals of the combined finger, so use the exterior seed's
        # nearest-point direction rather than pushing along a hidden back face.
        seed=hit+radial*.0009
        nearest=min((tree.find_nearest(seed) for tree in (trees[side],nails[(side,finger)])),key=lambda r:r[3])
        surface,outward,_,distance=nearest
        direction=(seed-surface).normalized() if distance>1e-8 else radial
        clearance=CONTACT_CLEARANCE
        if name=='P' and contact_positions and 'P' in contact_positions:
            # The final loop crosses the convex nail tip. A little extra
            # clearance prevents the polygonal tube chord grazing the nail;
            # ramp it with the existing distal slide instead of snapping.
            u=max(0,min(1,(bpy.context.scene.frame_current_final-1-5.64*60)/(.16*60)))
            clearance+=.00009*u*u*(3-2*u)
        return surface+direction*clearance
    points=[]
    for i,name in enumerate(route):
        section_start=len(points)
        c=contacts[name];center,front,across,side,finger=c
        prev=points[-1] if name in ['E','C'] and points else (contacts[route[i-1]][0] if i else center+across*.03)
        nxt=contacts[route[i+1]][0] if i<len(route)-1 else axle
        if free and i and route[i-1] in free:
            prior=next((contacts[route[j]][0] for j in range(i-2,-1,-1) if route[j] not in free),prev)
            prev=prev.lerp(prior,free[route[i-1]]['blend'])
        if free and i<len(route)-1 and route[i+1] in free:
            following=next((contacts[route[j]][0] for j in range(i+2,len(route)) if route[j] not in free),Vector(axle))
            nxt=nxt.lerp(following,free[route[i+1]]['blend'])
        def angle(p):
            v=p-center
            phi=math.atan2(v.dot(across),v.dot(front))
            return max(-1.25,min(1.25,phi))
        a,b=angle(prev),angle(nxt)
        if wraps and wraps.get(name,{}).get('outgoingTangentBlend',0):
            v=nxt-center;alpha=math.atan2(v.dot(across),v.dot(front));distance=math.hypot(v.dot(across),v.dot(front));radius=(collar(c,b)-center).length
            tangent=math.acos(min(1,radius/max(distance,1e-8)));choices=[alpha-tangent,alpha+tangent]
            target=min(choices,key=lambda phi:abs((phi-b+math.pi)%math.tau-math.pi))
            b+=((target-b+math.pi)%math.tau-math.pi)*wraps[name]['outgoingTangentBlend']
        if name in ['E','C']:
            # The incoming span must graze the ring contour, rather than
            # aim at a bone-centre-derived point through its distal pad.
            v=prev-center;alpha=math.atan2(v.dot(across),v.dot(front))%math.tau
            distance=math.hypot(v.dot(across),v.dot(front))
            radius=(collar(c,0)-center).length
            for _ in range(3):
                tangent=math.acos(min(1,radius/max(distance,1e-8)))
                # Keep the acquired winding branch as the hand turns through
                # the rear half-plane. Choosing the nearest frontal tangent
                # flips sides abruptly when atan2 crosses +/-pi.
                a=alpha-tangent
                radius=(collar(c,a)-center).length
            if name=='E':a=b+(a-b+math.pi)%math.tau-math.pi
        if abs(a-b)<.25:a-=.18;b+=.18
        if wraps and name in wraps:
            state=wraps[name];normal=Vector(state['worldNormal'])
            initial=math.atan2(normal.dot(across),normal.dot(front))
            blend=state['blend']
            def near(v):return (v-initial+math.pi)%math.tau-math.pi
            a=initial+(a-initial if name in ['E','C'] else near(a))*blend;b=initial+near(b)*blend
        touch_name=touch.get('name') if isinstance(touch,dict) else touch
        if exit_angles and name in exit_angles:b=exit_angles[name]
        if angle_offsets and name in angle_offsets:
            a+=angle_offsets[name][0];b+=angle_offsets[name][1]
        if angles_out is not None:angles_out[name]=[a,b]
        touch_angle=touch.get('angle',0) if isinstance(touch,dict) else 0
        if free and name in free and 'points' in free[name]:
            state=free[name]
            points.extend(Vector(state['center'])+(p-Vector(state['sourceCenter']))*(1-state['blend']) for p in state['points'])
        elif name==touch_name:points.append(collar(c,touch_angle))
        elif name=='P':
            points.extend(collar(c,b-math.tau+k*math.tau/40) for k in range(41))
        else:points.extend(collar(c,a+(b-a)*k/24) for k in range(25))
        if sections_out is not None:sections_out[name]=points[section_start:].copy()
    points.append(Vector(axle))
    if write:
        curve.splines.clear();s=curve.splines.new('POLY');s.points.add(len(points)-1)
        for p,out in zip(points,s.points):out.co=(*p,1)
    return points,contacts
