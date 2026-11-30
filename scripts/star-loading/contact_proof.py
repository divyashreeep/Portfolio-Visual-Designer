"""Static contact proof. Source meshes/materials remain unchanged.

Run inside the saved Star_Loading_Working scene. Contact collars are measured
against evaluated skin, so this proof can expose invalid routing before clips
are authored. It is deliberately separate from the website runtime.
"""
import bpy, math, json
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

ROOT = 'C:/Users/CFT 02/OneDrive/Documents/ChatGPT/Divya'
scene = bpy.data.scenes['Star_Loading_Working']
bpy.context.window.scene = scene
scene.frame_set(1)
for side, x, z, wrist, curls in [
    ('R', .02, 0, 18, [.08, 1.1, 1.05, .18, 1.1]),
    ('L', .14, -.045, 18, [.1, .08, .8, 1.05, 1.1]),
]:
    rig = bpy.data.objects['ARM_' + ('Right' if side == 'R' else 'Left') + '_Hand']
    rig.animation_data.action = None
    for track in rig.animation_data.nla_tracks: track.mute = True
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
        bone.rotation_mode = 'QUATERNION'
    rig.rotation_mode = 'QUATERNION'
    rig.rotation_quaternion = Quaternion((0, 0, 1), math.pi)
    rig.location = (x, 0 if side == 'R' else globals().get('STAR_LEFT_DEPTH', -.075), z)
    rig.pose.bones['Wrist.' + side].rotation_quaternion = Quaternion((0, 0, 1), math.radians(wrist))
    for finger, curl in zip(['Thumb','Index','Middle','Ring','Pinky'], curls):
        for part, factor in [('Proximal',1),('Middle',.85),('Distal',.55),
                             ('MCP_Volume',.5),('PIP_Volume',.7),('DIP_Volume',.7),('IP_Volume',.7)]:
            bone = rig.pose.bones.get(f'{finger}_{part}.{side}')
            if bone: bone.rotation_quaternion = Quaternion((1,0,0), curl * factor)
    if side == 'R':
        rig.pose.bones['Forearm.R'].rotation_quaternion=Quaternion((0,0,1),math.radians(28))
        rig.pose.bones['Thumb_Metacarpal.R'].rotation_quaternion=Quaternion((0,1,0),math.radians(6))@Quaternion((1,0,0),math.radians(4))
        for name,angle in [('Thumb_Proximal.R',10),('Thumb_Distal.R',7),('Thumb_MCP_Volume.R',5),('Thumb_IP_Volume.R',3.5)]:
            rig.pose.bones[name].rotation_quaternion=Quaternion((1,0,0),math.radians(angle))
        bpy.context.view_layer.update()
        rig.location+=Vector((x,0,z))-(rig.matrix_world@rig.pose.bones['Wrist.R'].head)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()
surfaces = {}
for side in ['R','L']:
    skin = bpy.data.objects[('Right' if side == 'R' else 'Left') + '_Hand_Skin']
    evaluated = skin.evaluated_get(deps)
    mesh = evaluated.to_mesh()
    verts = [skin.matrix_world @ v.co for v in mesh.vertices]
    surfaces[side] = BVHTree.FromPolygons(verts, [list(p.vertices) for p in mesh.polygons])
    evaluated.to_mesh_clear()

definitions = [('P','R','Middle','Middle',.95),('D','R','Middle','Distal',.55),
               ('B','L','Index','Distal',.64),('E','R','Ring','Distal',.64),
               ('C','L','Thumb','Distal',.64),('A','R','Thumb','Distal',.64)]
contacts = {}
for name, side, finger, part, fraction in definitions:
    rig = bpy.data.objects['ARM_' + ('Right' if side == 'R' else 'Left') + '_Hand']
    bone = rig.pose.bones[f'{finger}_{part}.{side}']
    center = rig.matrix_world @ bone.head.lerp(bone.tail, fraction)
    axis = (rig.matrix_world.to_3x3() @ (bone.tail-bone.head)).normalized()
    front = Vector((0,-1,0)); front = (front-axis*front.dot(axis)).normalized()
    across = axis.cross(front).normalized()
    radii = []
    for i in range(64):
        a = i * math.tau / 64
        radial = front*math.cos(a)+across*math.sin(a)
        hit, normal, face, distance = surfaces[side].ray_cast(center, radial, .018)
        radii.append(distance if hit is not None else .005)
    contacts[name] = {'side':side,'finger':finger,'part':part,'fraction':fraction,'center':center,'axis':axis,
                      'front':front,'across':across,'radii':radii}

def collar(c, angle):
    index = (angle % math.tau) / math.tau * 64
    i = int(index); mix = index-i
    radius = c['radii'][i%64]*(1-mix)+c['radii'][(i+1)%64]*mix + .0009
    return c['center'] + (c['front']*math.cos(angle)+c['across']*math.sin(angle))*radius

# Front-facing contact arcs, not fingertip endpoints. Each contact contributes
# a bent section of the same routed cord. Actual acquisitions will be authored
# only after this final contact proof has been reviewed.
route = ['P','B','E','C','A','D']
points=[]
for i,name in enumerate(route):
    c=contacts[name]
    prev=contacts[route[i-1]]['center'] if i else c['center']+c['across']*.03
    nxt=contacts[route[i+1]]['center'] if i<len(route)-1 else c['center']+Vector((-.015,0,-.115))
    def approach(p):
        v=p-c['center']
        return math.atan2(v.dot(c['across']),v.dot(c['front']))
    a,b=approach(prev),approach(nxt)
    # Exposed front half of the finger gives a visible wrap without routing
    # a straight segment through the skin. Keep handed directions continuous.
    a=max(-1.25,min(1.25,a)); b=max(-1.25,min(1.25,b))
    if abs(a-b)<.25: a-=.18; b+=.18
    if name == 'P':
        # A retained middle-phalanx throwing loop, distinct from the final distal
        # lift D. It must not be welded to the outgoing axle span.
        points.extend(collar(c,b-math.tau+k*math.tau/40) for k in range(41))
    else:
        points.extend(collar(c,a+(b-a)*k/12) for k in range(13))
axle=contacts['D']['center']+Vector((-.015,-.007,-.115))
yoyo=bpy.data.objects['RY8_Root']
yoyo.rotation_mode='XYZ'; yoyo.rotation_euler=(0,0,.55)
yoyo.location=axle
bpy.context.view_layer.update()
anchor=bpy.data.objects.get('RY8_String_Axle_Anchor')
if anchor:
    yoyo.location += axle-anchor.matrix_world.translation
    bpy.context.view_layer.update()
points.append(axle)
for ob in bpy.data.objects:
    if ob.name.startswith('RY8') and ('String' in ob.name or 'Braided' in ob.name):
        ob.hide_render=True
curve=bpy.data.curves['Star_Static_Route'];curve.splines.clear()
curve.bevel_depth=.00042;curve.bevel_resolution=3
spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
for p,out in zip(points,spline.points):out.co=(*p,1)
for name,c in contacts.items():
    marker=bpy.data.objects.get('QA_Contact_'+name)
    if not marker:
        marker=bpy.data.objects.new('QA_Contact_'+name,None);scene.collection.objects.link(marker)
    marker.location=c['center']

length=sum((b-a).length for a,b in zip(points,points[1:]))
report={'stage':'static contact proof; not animation approval','route':route,
        'routedLengthMetres':length,'axle':list(axle),'contacts':{}}
for name,c in contacts.items():
    report['contacts'][name]={'side':c['side'],'finger':c['finger'],'bone':c['finger']+'_'+c['part']+'.'+c['side'],
                             'boneFraction':c['fraction'],'center':list(c['center']),
                             'radiusMin':min(c['radii']),'radiusMax':max(c['radii'])}
with open(ROOT+'/qa/star-loading/static-surface-contacts.json','w') as f:json.dump(report,f,indent=2)
scene.cycles.samples=16
scene.render.filepath=ROOT+'/qa/star-loading/static-star-surface-proof.png'
if globals().get('STAR_PROOF_RENDER', True): bpy.ops.render.render(write_still=True)
if globals().get('STAR_PROOF_SAVE', True):
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/blender/star-loading/star-loading-contact-proof.blend')
print(json.dumps(report))
