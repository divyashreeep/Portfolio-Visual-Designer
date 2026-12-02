// Convert Blender surface samples into the exported skeleton's local space.
// No image decoding or rendering required; animation accessors remain uncompressed.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {Object3D,Vector3,Quaternion,Matrix4,PropertyBinding} from 'three';
const root=process.cwd(),v2=process.argv.includes('--v2'),qaRoot=v2?'qa/star-loading-v2':'qa/star-loading',assetRoot=v2?'qa/star-loading-v2/exports':'public/assets',b=fs.readFileSync(path.join(root,assetRoot,v2?'star-hands-v2.glb':'star-hands.glb'));
const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),offset=20+b.readUInt32LE(12)+8,bin=b.subarray(offset);
function accessor(i){const a=j.accessors[i],v=j.bufferViews[a.bufferView];if(a.componentType!==5126)throw Error('Expected float animation');return new Float32Array(bin.buffer,bin.byteOffset+(v.byteOffset||0)+(a.byteOffset||0),a.count*({SCALAR:1,VEC3:3,VEC4:4,MAT4:16}[a.type]));}
const objects=j.nodes.map(n=>{const o=new Object3D();o.name=n.name;if(n.matrix){o.matrix.fromArray(n.matrix);o.matrix.decompose(o.position,o.quaternion,o.scale);}else{o.position.fromArray(n.translation??[0,0,0]);o.quaternion.fromArray(n.rotation??[0,0,0,1]);o.scale.fromArray(n.scale??[1,1,1]);}return o;});
j.nodes.forEach((n,i)=>(n.children??[]).forEach(c=>objects[i].add(objects[c])));
const scene=new Object3D();j.scenes[j.scene??0].nodes.forEach(i=>scene.add(objects[i]));
const channels=j.animations.flatMap(a=>a.channels.map(c=>{const s=a.samplers[c.sampler];return {...c,times:accessor(s.input),values:accessor(s.output),interpolation:s.interpolation??'LINEAR'};}));
const qa=[],q1=new Quaternion(),q2=new Quaternion();
function evaluate(t){for(const c of channels){const n=objects[c.target.node],count=c.target.path==='rotation'?4:3,times=c.times;let k=0;while(k<times.length-2&&times[k+1]<t)k++;const u=Math.max(0,Math.min(1,(t-times[k])/(times[k+1]-times[k]||1))),a=k*count,z=Math.min(k+1,times.length-1)*count;
 if(c.target.path==='rotation'){q1.fromArray(c.values,a);q2.fromArray(c.values,z);n.quaternion.copy(q1).slerp(q2,u);}else{const v=c.target.path==='translation'?n.position:n.scale;v.set(...[0,1,2].map(i=>c.values[a+i]+(c.values[z+i]-c.values[a+i])*u));}}
 scene.updateMatrixWorld(true);}
const definitions=[['P','Middle_Middle.R',41],['B','Index_Distal.L',13],['E','Ring_Distal.R',13],['C','Thumb_Distal.L',13],['A','Thumb_Distal.R',13],['D','Middle_Distal.R',13]];
const rows=fs.readdirSync(path.join(root,qaRoot,'contact-bake')).filter(f=>f.endsWith('.json')).sort().flatMap(f=>JSON.parse(fs.readFileSync(path.join(root,qaRoot,'contact-bake',f))));
const contacts=definitions.map(([id,name,originalCount])=>{const node=j.nodes.findIndex(n=>n.name===name);if(node<0)throw Error('Missing '+name);const collarCount=v2?Math.max(...rows.map(r=>r.sections[id]?.length??0))-64:originalCount;return {id,bone:PropertyBinding.sanitizeNodeName(name),node,count:collarCount+(v2?64:0),collarCount};});
if(rows.length!==367)throw Error('Expected 367 frames, got '+rows.length);
const capBake=JSON.parse(fs.readFileSync(path.join(root,qaRoot,'forearm-caps.json')));
if(capBake.frames.length!==rows.length)throw Error('Forearm measurements do not match the clip');
const capOffset=8+contacts.reduce((n,c)=>n+c.count*3,0),landmarkOffset=capOffset+48,stride=landmarkOffset+36,data=new Float32Array(rows.length*stride),point=new Vector3(),inverse=new Matrix4();
const convert=p=>[p[0],p[2],-p[1]];
let maxBoneError=0,minReserve=1;
for(let frame=0;frame<rows.length;frame++){const r=rows[frame],base=frame*stride;evaluate(r.time);let active=0,owned=0,offset=base+8;
 for(let index=0;index<contacts.length;index++){const c=contacts[index],points=r.sections[c.id];if(points){active|=1<<index;if(!r.free.includes(c.id))owned|=1<<index;inverse.copy(objects[c.node].matrixWorld).invert();
   for(let k=0;k<c.count;k++){point.fromArray(convert(points[k]));if(owned&(1<<index))point.applyMatrix4(inverse);point.toArray(data,offset+k*3);}
   const matrix=r.bones[c.id],blenderHead=convert([matrix[0][3],matrix[1][3],matrix[2][3]]),actual=new Vector3().setFromMatrixPosition(objects[c.node].matrixWorld);maxBoneError=Math.max(maxBoneError,actual.distanceTo(new Vector3(...blenderHead)));
 }offset+=c.count*3;}
 data.set([active,owned,...convert(r.axle),r.spin,r.visibleLength,r.woundReserve],base);minReserve=Math.min(minReserve,r.woundReserve);
 data.set(capBake.frames[frame].flatMap(convert),base+capOffset);
 contacts.forEach((c,index)=>{const points=r.sections[c.id];data.set(points?convert(points[Math.floor(c.collarCount/2)]):[0,0,0],base+landmarkOffset+index*3);});
 data.set(capBake.tips[frame].flatMap(convert),base+landmarkOffset+18);
}
// An absent collar is represented by its collapsed point on the new routed span.
// This lets the preceding live collar straighten continuously before removal.
for(let frame=1;frame<rows.length;frame++)for(let i=0,off=8;i<contacts.length;off+=contacts[i++].count*3){const bit=1<<i,prev=(frame-1)*stride,cur=frame*stride;if((data[prev]&bit)&&!(data[cur]&bit)){
 const r=rows[frame],before=contacts.slice(0,i).reverse().find(c=>r.sections[c.id]),after=contacts.slice(i+1).find(c=>r.sections[c.id]);const a=new Vector3(...convert(r.sections[before.id].at(-1))),z=new Vector3(...convert(after?r.sections[after.id][0]:r.axle)),v=z.clone().sub(a);point.fromArray(data,prev+off);if(data[prev+1]&bit)point.applyMatrix4(objects[contacts[i].node].matrixWorld);const u=Math.max(0,Math.min(1,point.sub(a).dot(v)/(v.lengthSq()||1)));point.copy(a).addScaledVector(v,u);for(let k=0;k<contacts[i].count;k++)point.toArray(data,cur+off+k*3);
}}
const maxLocalSteps=contacts.map((c,index)=>{let maximum=0,time=0,offset=8;for(let k=0;k<index;k++)offset+=contacts[k].count*3;for(let frame=1;frame<rows.length;frame++){const a=(frame-1)*stride,z=frame*stride,bit=1<<index;if(!(data[a+1]&bit)||!(data[z+1]&bit))continue;for(let k=0;k<c.count;k++){const step=new Vector3().fromArray(data,a+offset+k*3).distanceTo(new Vector3().fromArray(data,z+offset+k*3));if(step>maximum){maximum=step;time=frame/60;}}}return {contact:c.id,metres:maximum,time};});
const totalCordLength=v2?JSON.parse(fs.readFileSync(path.join(root,qaRoot,'full-motion-audit.json'))).totalCordLength:1;
const meta={version:2,fps:60,frames:rows.length,duration:6.1,stride,header:['activeMask','boneOwnedMask','axleX','axleY','axleZ','spin','visibleLength','woundReserve'],contacts,caps:{offset:capOffset,points:16,perHand:8,handOrder:capBake.hands,endBandMetres:capBake.endBandMetres},landmarks:{offset:landmarkOffset,count:12,description:'Six surface contacts followed by their six finger tips; owners repeat modulo six.'},maxBoneError,minReserve,totalCordLength,maxVisibleLength:totalCordLength-minReserve,maxLocalSteps,interpretation:'Hidden string routing is an authored approximation of the primary tutorial; contact order and visible poses were reconstructed from it. The throwing loop release into the hero is an intentional artistic adaptation.'};
if(v2){meta.choreographyVersion=2;meta.spanPoints=64;meta.contactClearanceMetres=.00070;}
if(v2&&contacts[0].collarCount===81){
 meta.contactSurfaceRevision=4;meta.contactClearanceMetres=.00056;meta.renderSamples=1280;
 // Contact repairs must not drive the existing responsive camera differently.
 const before=JSON.parse(fs.readFileSync(path.join(root,'qa/string-contact-v4/before-exports/star-contacts.json'))),bytes=fs.readFileSync(path.join(root,'qa/string-contact-v4/before-exports/star-contacts.bin')),reference=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
 for(let f=0;f<rows.length;f++)for(let k=0;k<36;k++)data[f*stride+landmarkOffset+k]=reference[f*before.stride+before.landmarks.offset+k];
 meta.framingReference='Approved V3 contact/tip bounds retained; string-only repair';
 const renderPath=path.join(root,qaRoot,'render-curve.json');
 if(fs.existsSync(renderPath)){
  const hash=createHash('sha256');fs.readdirSync(path.join(root,qaRoot,'contact-bake')).filter(f=>f.endsWith('.json')).sort().forEach(f=>hash.update(fs.readFileSync(path.join(root,qaRoot,'contact-bake',f))));
  const bakedReport=JSON.parse(fs.readFileSync(path.join(root,'qa/string-contact-v4/render-constraint-report.json')));
  if(hash.digest('hex')!==bakedReport.sourceSHA256)throw Error('Constrained curve is stale: rebake against the current contact route before export');
  meta.contactSourceSHA256=bakedReport.sourceSHA256;
  const renderRows=JSON.parse(fs.readFileSync(renderPath)),count=1281,curve=new Float32Array(rows.length*count*4),tags=new Uint32Array(curve.buffer),packed=!!renderRows[0].normals,normal=new Vector3();
  if(renderRows[0].wrapSmoothingRevision)meta.contactSurfaceRevision=renderRows[0].wrapSmoothingRevision;
  if(renderRows.length!==rows.length)throw Error('Incomplete constrained render curve');
  for(let f=0;f<rows.length;f++){
   evaluate(rows[f].time);const inverses=contacts.map(c=>objects[c.node].matrixWorld.clone().invert());
   for(let k=0;k<count;k++){
    const owner=renderRows[f].owners[k];point.fromArray(convert(renderRows[f].points[k]));if(owner>=0)point.applyMatrix4(inverses[owner]);
    const at=(f*count+k)*4;point.toArray(curve,at);
    if(packed){
     normal.fromArray(convert(renderRows[f].normals[k]));const weight=normal.length();if(owner>=0&&weight)normal.transformDirection(inverses[owner]).multiplyScalar(weight);
     const encode=v=>Math.max(1,Math.min(255,Math.round(v*127)+128));
     tags[at+3]=((owner+1)|(encode(normal.x)<<8)|(encode(normal.y)<<16)|(encode(normal.z)<<24))>>>0;
    }else curve[at+3]=owner;
   }
  }
  fs.writeFileSync(path.join(root,assetRoot,'star-render-curve.bin'),Buffer.from(curve.buffer));
  meta.renderCurve={file:'star-render-curve.bin',count,components:4,packedNormals:packed,description:'Collision-constrained XYZ in contact-bone local space for owner>=0; wrapper space otherwise. Fourth word packs owner+1 in low byte and signed normalized padding direction in the upper bytes (128=zero).'};
 }
}
if(maxBoneError>.00002)throw Error('Exported skeleton round-trip error '+maxBoneError);
fs.writeFileSync(path.join(root,assetRoot,'star-contacts.bin'),Buffer.from(data.buffer));fs.writeFileSync(path.join(root,assetRoot,'star-contacts.json'),JSON.stringify(meta));console.log(meta);
