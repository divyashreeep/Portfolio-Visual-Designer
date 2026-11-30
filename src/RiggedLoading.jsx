import {useEffect,useMemo,useRef,useState} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {useGLTF} from '@react-three/drei';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {AnimationMixer,BufferGeometry,BufferAttribute,DynamicDrawUsage,Vector3,Quaternion,Euler,Color} from 'three';
import {CONFIG,pose} from './choreography.js';
import {stringState} from './StringRig.js';
import {createLoadingFraming,auditForearmFraming} from './loadingFraming.js';

const COUNT=320,SIDES=6,AXLE=new Vector3(.0039,.0003,0);
const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);};
function resample(points,out){let length=0;const distances=[0];for(let i=1;i<points.length;i++){length+=points[i].distanceTo(points[i-1]);distances.push(length);}let k=1;for(let i=0;i<out.length;i++){const d=length*i/(out.length-1);while(k<points.length-1&&distances[k]<d)k++;out[i].copy(points[k-1]).lerp(points[k],(d-distances[k-1])/(distances[k]-distances[k-1]||1));}}

// Skeletal clips and contact samples share the existing master GSAP playhead.
// All transforms are mutated inside the Canvas loop; no secondary RAF/timeline.
export function RiggedLoading({score,stage,onReady,onError,active}){
 const gltf=useGLTF('/assets/star-hands.glb','/draco/'),{viewport,size,camera,gl,scene:world}=useThree();
 const model=useMemo(()=>{
  const instance=clone(gltf.scene);
  // The twelve animated hand/nail meshes retain rest-pose bounds in glTF.
  // Those bounds are unsuitable for the close, moving intro framing.
  instance.traverse(object=>{if(object.isSkinnedMesh)object.frustumCulled=false;});
  return instance;
 },[gltf.scene]);
 const mixer=useMemo(()=>new AnimationMixer(model),[model]);
 const [packet,setPacket]=useState(null),wrapper=useRef(),mesh=useRef(),outline=useRef();
 const framing=useMemo(()=>packet?createLoadingFraming(packet,size.width,size.height,viewport.width,viewport.height,camera.position.z):null,[packet,size.width,size.height,viewport.width,viewport.height,camera]);
 useEffect(()=>{if(framing&&stage.current){stage.current.dataset.viewport=`${size.width}x${size.height}`;stage.current.dataset.framing=JSON.stringify({zoom:framing.zoom,fit:framing.fit,maxPanHeight:framing.down/viewport.height,...auditForearmFraming(packet,framing,size.width,size.height,viewport.height,camera.position.z)});}},[framing,packet,stage,size.width,size.height,viewport.height,camera]);
 const outlineShader=useMemo(()=>({thickness:{value:.01}}),[]);
 const expandOutline=useMemo(()=>shader=>{shader.uniforms.cordOutline=outlineShader.thickness;shader.vertexShader='uniform float cordOutline;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n transformed += normal * cordOutline;');},[outlineShader]);
 const geometry=useMemo(()=>{const g=new BufferGeometry(),positions=new Float32Array((COUNT+1)*SIDES*3),normals=new Float32Array(positions.length),indices=[];for(let i=0;i<COUNT;i++)for(let j=0;j<SIDES;j++){const a=i*SIDES+j,b=i*SIDES+(j+1)%SIDES,c=a+SIDES,d=b+SIDES;indices.push(a,b,c,b,d,c);}g.setAttribute('position',new BufferAttribute(positions,3).setUsage(DynamicDrawUsage));g.setAttribute('normal',new BufferAttribute(normals,3).setUsage(DynamicDrawUsage));g.setIndex(indices);return g;},[]);
 const r=useMemo(()=>({raw:[],centres:Array.from({length:COUNT+1},()=>new Vector3()),from:Array.from({length:COUNT+1},()=>new Vector3()),to:Array.from({length:COUNT+1},()=>new Vector3()),a:new Vector3(),b:new Vector3(),tangent:new Vector3(),normal:new Vector3(),binormal:new Vector3(),radial:new Vector3(),project:new Vector3(),axle:new Vector3(),q:new Quaternion(),endQ:new Quaternion(),startQ:new Quaternion().setFromEuler(new Euler(.03,Math.PI+.45,.03)),start:new Vector3(),end:new Vector3(),c1:new Vector3(),c2:new Vector3(),paper:new Color(CONFIG.paper),blue:new Color(CONFIG.blue),colour:new Color(),pose:{axle:new Vector3(),quaternion:new Quaternion(),scale:1,spin:0}}),[]);
 useEffect(()=>{
  const abort=new AbortController();
  Promise.all([
   fetch('/assets/star-contacts.json',{signal:abort.signal}).then(v=>{if(!v.ok)throw Error('Contact metadata unavailable');return v.json();}),
   fetch('/assets/star-contacts.bin',{signal:abort.signal}).then(v=>{if(!v.ok)throw Error('Contact animation unavailable');return v.arrayBuffer();})
  ]).then(async([meta,buffer])=>{
   const data=new Float32Array(buffer);if(data.length!==meta.frames*meta.stride)throw Error('Incomplete contact animation');
   const bones=meta.contacts.map(c=>{const bone=model.getObjectByName(c.bone);if(!bone)throw Error('Missing contact bone '+c.bone);return bone;});
   if(abort.signal.aborted)return;setPacket({meta,data,bones});
   await gl.compileAsync(model,camera,world);await score.current.warmYoyo?.();
   if(!abort.signal.aborted)onReady();
  }).catch(e=>{if(!abort.signal.aborted&&e.name!=='AbortError')onError(e.message);});
  return()=>abort.abort();
 },[model,onReady,onError,gl,camera,world,score]);
 useEffect(()=>{gltf.animations.forEach(clip=>mixer.clipAction(clip).play());return()=>{mixer.stopAllAction();mixer.uncacheRoot(model);delete score.current.riggedPose;};},[mixer,model,gltf.animations,score]);
 useEffect(()=>()=>geometry.dispose(),[geometry]);
 useFrame(()=>{
  if(!packet||!wrapper.current)return;
  if(active){wrapper.current.visible=false;return;}
  const t=score.current.time,{meta,data,bones}=packet,at=Math.min(meta.duration,t),frame=Math.min(meta.frames-1,Math.floor(at*meta.fps)),next=Math.min(meta.frames-1,frame+1),u=at*meta.fps-frame,base=frame*meta.stride,z=next*meta.stride;
  const {portrait,fit,pitch,offsetX,offsetY,offsetZ}=framing,pan=framing.downTrack[frame]+(framing.downTrack[next]-framing.downTrack[frame])*u;
  wrapper.current.scale.setScalar(fit);wrapper.current.rotation.x=pitch;wrapper.current.position.set(offsetX,offsetY-pan-viewport.height*portrait*.25*smooth(5.56,6.1,t),offsetZ);
  // AnimationMixer wraps at its endpoint. Hold the last authored pose explicitly.
  mixer.setTime(Math.min(6.1-1e-6,at));wrapper.current.updateWorldMatrix(true,true);
  if(score.current.capture&&stage.current){stage.current.dataset.handDebug=JSON.stringify({fit,time:mixer.time,duration:gltf.animations[0].duration,tracks:gltf.animations[0].tracks.slice(0,5).map(t=>t.name),bones:bones.map(b=>b.getWorldPosition(new Vector3()).toArray()),rigs:['ARM_Right_Hand','ARM_Left_Hand'].map(n=>model.getObjectByName(n)?.position.toArray())});}
  wrapper.current.visible=!active&&t<6.2;
  let offset=8;r.raw.length=0;
  for(let i=0;i<meta.contacts.length;i++){
   const c=meta.contacts[i],bit=1<<i;
   if(data[base]&bit)for(let k=0;k<c.count;k++){
    r.a.fromArray(data,base+offset+k*3);r.b.fromArray(data,z+offset+k*3);
    if(data[base+1]&bit)r.a.applyMatrix4(bones[i].matrixWorld);else wrapper.current.localToWorld(r.a);
    if(data[z+1]&bit)r.b.applyMatrix4(bones[i].matrixWorld);else wrapper.current.localToWorld(r.b);
    const index=r.raw.length;r.raw.push((r.pool??=[])[index]??(r.pool[index]=new Vector3()));r.raw[index].copy(r.a).lerp(r.b,u);
   }
   offset+=c.count*3;
  }
  r.axle.fromArray(data,base+2);r.a.fromArray(data,z+2);r.axle.lerp(r.a,u);wrapper.current.localToWorld(r.axle);
  // Responsive safety: keep the moving body inside the frame while the existing
  // forearm ends continue beyond its edge. The available wound cord absorbs this
  // small framing adjustment; contact collars still follow the actual bones.
  const margin=.037*fit+viewport.height*.045,edgeBlend=smooth(.35,.85,t);
  r.axle.x+=(Math.max(-viewport.width/2+margin,Math.min(viewport.width/2-margin,r.axle.x))-r.axle.x)*edgeBlend;
  r.axle.y+=(Math.max(-viewport.height/2+margin,Math.min(viewport.height/2-margin,r.axle.y))-r.axle.y)*edgeBlend;
  r.pose.axle.copy(r.axle);r.pose.scale=fit;r.pose.quaternion.copy(r.startQ);r.pose.spin=data[base+5]+(data[z+5]-data[base+5])*u;
  let routed=0;for(let i=1;i<r.raw.length;i++)routed+=r.raw[i].distanceTo(r.raw[i-1]);routed+=r.raw.at(-1).distanceTo(r.axle);
  r.metres=routed/fit;r.reserve=packet.meta.totalCordLength-r.metres;
  // Framing adjustments pay cord out of the same calibrated reserve. They
  // must also change axle winding, rather than stretching the visible strand.
  r.pose.spin-=(r.metres-(data[base+6]+(data[z+6]-data[base+6])*u))/.0039;
  if(t>6.1){
   const v=Math.min(1,(t-6.1)/1.9),e=smooth(6.1,8,t),final=pose(8,size.width<650,size.width/size.height);
   r.endQ.setFromEuler(new Euler(final.rx,final.ry,final.rz));const endScale=final.diameter*viewport.height/.06;
   r.end.set((final.x-.5)*viewport.width,(.5-final.y)*viewport.height,0);r.a.copy(AXLE).multiplyScalar(endScale).applyQuaternion(r.endQ);r.end.add(r.a);
   r.start.copy(r.axle);
   const last=(meta.frames-1)*meta.stride,previous=last-meta.stride;
   r.b.fromArray(data,last+2);r.a.fromArray(data,previous+2);r.b.sub(r.a).multiplyScalar(meta.fps*fit).applyQuaternion(wrapper.current.quaternion);
   if(r.start.y<=-viewport.height/2+margin+.001&&r.b.y<0)r.b.y=0;
   // Match the source trajectory's terminal velocity, then arrive with zero
   // velocity. Growth/tilt have their own smooth, stationary endpoints.
   r.c1.copy(r.start).addScaledVector(r.b,1.9/3);r.c2.copy(r.end);
   r.pose.axle.copy(r.start).multiplyScalar((1-v)**3).addScaledVector(r.c1,3*(1-v)**2*v).addScaledVector(r.c2,3*(1-v)*v*v).addScaledVector(r.end,v**3);
   r.pose.scale=fit+(endScale-fit)*e;r.pose.quaternion.slerp(r.endQ,e);
   const initial=r.pose.spin;
   r.a.fromArray(data,previous+8);wrapper.current.localToWorld(r.a);r.b.fromArray(data,previous+2);wrapper.current.localToWorld(r.b);
   r.b.x=Math.max(-viewport.width/2+margin,Math.min(viewport.width/2-margin,r.b.x));r.b.y=Math.max(-viewport.height/2+margin,Math.min(viewport.height/2-margin,r.b.y));
   const previousSpin=data[previous+5]-(r.a.distanceTo(r.b)/fit-data[previous+6])/.0039,velocity=(initial-previousSpin)*meta.fps,target=Math.round((initial+velocity*.95)/(Math.PI*2))*Math.PI*2;
   r.pose.spin=(2*v**3-3*v*v+1)*initial+(v**3-2*v*v+v)*1.9*velocity+(-2*v**3+3*v*v)*target;
  }
  score.current.riggedPose=r.pose;
 },-2.5);
 useFrame(()=>{
  if(active){mesh.current.visible=false;outline.current.visible=false;if(score.current.capture&&stage.current&&r.lastCapture!==8){score.current.frames.push({t:8,model:score.current.modelInstance,...score.current.introModel});stage.current.dataset.trace=JSON.stringify(score.current.frames);r.lastCapture=8;}return;}
  if(!packet||!r.raw.length)return;const t=score.current.time;
  mesh.current.visible=!active;outline.current.visible=!active;
  // The final point is the live model axle after its transform has been applied.
  r.raw.push(r.axle.copy(score.current.riggedAxle??r.pose.axle));resample(r.raw,r.centres);
  if(t>6.1){
   const e=smooth(6.1,8,t),legacy=stringState(8,size.width,size.height,score.current.projection);
   const world=legacy.samples.map(([x,y])=>new Vector3(x/size.width*2-1,1-y/size.height*2,0).unproject(camera));
   // Unproject at the live axle's depth, rather than at the near plane.
   r.project.copy(r.axle).project(camera);for(let i=0;i<world.length;i++)world[i].set(legacy.samples[i][0]/size.width*2-1,1-legacy.samples[i][1]/size.height*2,r.project.z).unproject(camera);
   resample(world,r.to);for(let i=0;i<=COUNT;i++)r.centres[i].lerp(r.to[i],e);
  }
  r.centres[COUNT].copy(r.axle);
  if(score.current.capture&&r.lastCapture!==t){
   let length=0;for(let i=1;i<=COUNT;i++)length+=r.centres[i].distanceTo(r.centres[i-1]);
   score.current.frames.push({t,model:score.current.modelInstance,...score.current.introModel,axle:r.axle.toArray(),visibleWorldLength:length,metres:r.metres,reserve:r.reserve,contacts:packet.data[Math.min(366,Math.floor(Math.min(t,6.1)*60))*packet.meta.stride]});
   if(score.current.frames.length>1200)score.current.frames.shift();r.lastCapture=t;
   if(score.current.frames.length%8===0&&stage.current)stage.current.dataset.trace=JSON.stringify(score.current.frames);
  }
  const colour=smooth(CONFIG.colour.start,CONFIG.colour.end,t),radius=Math.max(viewport.height/size.height*.8,.00042*r.pose.scale);
  r.colour.copy(r.blue).lerp(r.paper,colour);mesh.current.material.color.copy(r.colour);outline.current.material.opacity=Math.sin(Math.PI*colour)*.8;
  outlineShader.thickness.value=viewport.height/size.height*.85;
  if(score.current.capture&&stage.current){stage.current.dataset.rendererInfo=JSON.stringify(score.current.rendererInfo);stage.current.dataset.renderMetrics=JSON.stringify(score.current.renderMetrics);}
  const p=geometry.attributes.position.array,n=geometry.attributes.normal.array;r.normal.set(0,0,1);
  for(let i=0;i<=COUNT;i++){
   r.tangent.copy(r.centres[Math.min(COUNT,i+1)]).sub(r.centres[Math.max(0,i-1)]).normalize();r.normal.addScaledVector(r.tangent,-r.normal.dot(r.tangent));if(r.normal.lengthSq()<1e-8)r.normal.set(0,1,0);r.normal.normalize();r.binormal.crossVectors(r.tangent,r.normal).normalize();
   for(let j=0;j<SIDES;j++){const angle=j/SIDES*Math.PI*2,k=(i*SIDES+j)*3;r.radial.copy(r.normal).multiplyScalar(Math.cos(angle)).addScaledVector(r.binormal,Math.sin(angle));r.a.copy(r.centres[i]).addScaledVector(r.radial,radius);r.a.toArray(p,k);r.radial.toArray(n,k);}
  }
  geometry.attributes.position.needsUpdate=true;geometry.attributes.normal.needsUpdate=true;
  const el=stage.current;if(el&&!active){el.style.backgroundColor=r.colour.copy(r.paper).lerp(r.blue,colour).getStyle();el.style.setProperty('--home',smooth(7.5,8,t));el.style.setProperty('--progress',`${t/8*100}%`);el.dataset.time=t.toFixed(3);el.dataset.phase=t<1?'enter':t<3.75?'formation':t<4.65?'star-hold':t<5.56?'release':t<7.5?'swing':'arrival';el.dataset.modelInstance=score.current.modelInstance??'';el.dataset.contacts=packet.meta.contacts.filter((c,i)=>packet.data[Math.min(366,Math.floor(Math.min(t,6.1)*60))*packet.meta.stride]&(1<<i)).map(c=>c.id).join(',');el.dataset.axle=score.current.projection?.axle.join(',')??'';el.dataset.stringEnd=el.dataset.axle;}
 },-1.5);
 return <><group ref={wrapper}><primitive object={model} dispose={null}/></group><mesh ref={outline} geometry={geometry} frustumCulled={false} visible={false} renderOrder={-1}><meshBasicMaterial color={CONFIG.blue} transparent opacity={0} depthWrite={false} toneMapped={false} onBeforeCompile={expandOutline}/></mesh><mesh ref={mesh} geometry={geometry} frustumCulled={false} visible={false}><meshBasicMaterial color={CONFIG.blue} toneMapped={false}/></mesh></>;
}
