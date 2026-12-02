import {useEffect,useMemo,useRef,useState} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {useGLTF} from '@react-three/drei';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {AnimationMixer,BufferGeometry,BufferAttribute,DynamicDrawUsage,Vector3,Quaternion,Euler,Color} from 'three';
import {CONFIG} from './choreography.js';
import {createLoadingFraming,auditForearmFraming} from './loadingFraming.js';
import {heroArrival,sampleArrivalCord} from './introArrival.js';
import {TOY} from './hero/HeroPhysics.js';

const COUNT=1280,SIDES=6,AXLE=new Vector3(.0039,.0003,0);
const V2_REVIEW=import.meta.env.DEV&&new URLSearchParams(location.search).has('v2');
const STAGE1_REVIEW=!V2_REVIEW&&import.meta.env.DEV&&new URLSearchParams(location.search).has('stage1');
const ASSET_ROOT=V2_REVIEW?'/qa/star-loading-v2/exports':'/assets';
const HAND_SOURCES=STAGE1_REVIEW?['/assets/star-hands.glb','/qa/star-loading-v2/exports/stage1-static-hands.glb']:[`${ASSET_ROOT}/${V2_REVIEW?'star-hands-v2.glb':'star-hands.glb'}`];
const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);};
function resample(points,out){let length=0;const distances=[0];for(let i=1;i<points.length;i++){length+=points[i].distanceTo(points[i-1]);distances.push(length);}let k=1;for(let i=0;i<out.length;i++){const d=length*i/(out.length-1);while(k<points.length-1&&distances[k]<d)k++;out[i].copy(points[k-1]).lerp(points[k],(d-distances[k-1])/(distances[k]-distances[k-1]||1));}}

// Skeletal clips and contact samples share the existing master GSAP playhead.
// All transforms are mutated inside the Canvas loop; no secondary RAF/timeline.
export function RiggedLoading({score,stage,onReady,onError,active}){
 const [gltf,reviewGltf]=useGLTF(HAND_SOURCES,'/draco/'),{viewport,size,camera,gl,scene:world}=useThree();
 const model=useMemo(()=>{
  const instance=clone(gltf.scene);
  // The twelve animated hand/nail meshes retain rest-pose bounds in glTF.
  // Those bounds are unsuitable for the close, moving intro framing.
  instance.traverse(object=>{if(object.isSkinnedMesh)object.frustumCulled=false;});
  return instance;
 },[gltf.scene]);
 const mixer=useMemo(()=>new AnimationMixer(model),[model]);
 const actions=useRef({source:[],review:[]});
 const [packet,setPacket]=useState(null),wrapper=useRef(),mesh=useRef(),outline=useRef();
 const framing=useMemo(()=>packet?createLoadingFraming(packet,size.width,size.height,viewport.width,viewport.height,camera.position.z):null,[packet,size.width,size.height,viewport.width,viewport.height,camera]);
 const arrival=useMemo(()=>heroArrival(size.width,size.height,viewport.height),[size.width,size.height,viewport.height]);
 useEffect(()=>{if(framing&&stage.current){stage.current.dataset.viewport=`${size.width}x${size.height}`;stage.current.dataset.framing=JSON.stringify({zoom:framing.zoom,fit:framing.fit,maxPanHeight:framing.down/viewport.height,...auditForearmFraming(packet,framing,size.width,size.height,viewport.height,camera.position.z)});}},[framing,packet,stage,size.width,size.height,viewport.height,camera]);
 const outlineShader=useMemo(()=>({thickness:{value:.01}}),[]);
 const stringShader=useMemo(()=>({introWipe:{value:0},introWidth:{value:1},introPaper:{value:new Color(CONFIG.paper)},introBlue:{value:new Color(CONFIG.blue)}}),[]);
 const applyStringWipe=useMemo(()=>shader=>{
  Object.assign(shader.uniforms,stringShader);
  shader.fragmentShader='uniform float introWipe;\nuniform float introWidth;\nuniform vec3 introPaper;\nuniform vec3 introBlue;\n'+shader.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n diffuseColor.rgb = gl_FragCoord.x <= introWipe * introWidth ? introPaper : introBlue;');
 },[stringShader]);
 const expandOutline=useMemo(()=>shader=>{shader.uniforms.cordOutline=outlineShader.thickness;shader.vertexShader='uniform float cordOutline;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n transformed += normal * cordOutline;');},[outlineShader]);
 const geometry=useMemo(()=>{const g=new BufferGeometry(),positions=new Float32Array((COUNT+1)*SIDES*3),normals=new Float32Array(positions.length),indices=[];for(let i=0;i<COUNT;i++)for(let j=0;j<SIDES;j++){const a=i*SIDES+j,b=i*SIDES+(j+1)%SIDES,c=a+SIDES,d=b+SIDES;indices.push(a,b,c,b,d,c);}g.setAttribute('position',new BufferAttribute(positions,3).setUsage(DynamicDrawUsage));g.setAttribute('normal',new BufferAttribute(normals,3).setUsage(DynamicDrawUsage));g.setIndex(indices);return g;},[]);
 const r=useMemo(()=>({raw:[],centres:Array.from({length:COUNT+1},()=>new Vector3()),from:Array.from({length:COUNT+1},()=>new Vector3()),to:Array.from({length:COUNT+1},()=>new Vector3()),a:new Vector3(),b:new Vector3(),tangent:new Vector3(),normal:new Vector3(),binormal:new Vector3(),radial:new Vector3(),project:new Vector3(),axle:new Vector3(),q:new Quaternion(),endQ:new Quaternion(),startQ:new Quaternion().setFromEuler(new Euler(.03,Math.PI+.45,.03)),start:new Vector3(),end:new Vector3(),c1:new Vector3(),c2:new Vector3(),paper:new Color(CONFIG.paper),blue:new Color(CONFIG.blue),colour:new Color(),pose:{axle:new Vector3(),quaternion:new Quaternion(),scale:1,spin:0}}),[]);
 const arrivalCord=useMemo(()=>sampleArrivalCord(arrival,viewport.height,COUNT,r.to),[arrival,viewport.height,r]);
 useEffect(()=>{
  const abort=new AbortController();
  Promise.all([
   fetch(`${ASSET_ROOT}/star-contacts.json`,{signal:abort.signal}).then(v=>{if(!v.ok)throw Error('Contact metadata unavailable');return v.json();}),
   fetch(`${ASSET_ROOT}/star-contacts.bin`,{signal:abort.signal}).then(v=>{if(!v.ok)throw Error('Contact animation unavailable');return v.arrayBuffer();}),
   STAGE1_REVIEW?fetch('/qa/star-loading-v2/static-contacts.json',{signal:abort.signal}).then(v=>{if(!v.ok)throw Error('Review contacts unavailable');return v.json();}):null
  ]).then(async([meta,buffer,review])=>{
   const data=new Float32Array(buffer);if(data.length!==meta.frames*meta.stride)throw Error('Incomplete contact animation');
   const bones=meta.contacts.map(c=>{const bone=model.getObjectByName(c.bone);if(!bone)throw Error('Missing contact bone '+c.bone);return bone;});
   let curve=null;
   if(meta.renderCurve){
    const response=await fetch(`${ASSET_ROOT}/${meta.renderCurve.file}`,{signal:abort.signal});if(!response.ok)throw Error('Constrained cord unavailable');
    curve=new Float32Array(await response.arrayBuffer());
    if(meta.renderCurve.count!==COUNT+1||curve.length!==meta.frames*(COUNT+1)*4)throw Error('Incomplete constrained cord');
   }
   if(abort.signal.aborted)return;setPacket({meta,data,bones,review,curve,curveTags:curve?new Uint32Array(curve.buffer):null});
   await gl.compileAsync(model,camera,world);await score.current.warmYoyo?.();
   if(!abort.signal.aborted)onReady();
  }).catch(e=>{if(!abort.signal.aborted&&e.name!=='AbortError')onError(e.message);});
  return()=>abort.abort();
 },[model,onReady,onError,gl,camera,world,score]);
 useEffect(()=>{
  // Strict Mode runs setup/cleanup/setup. uncacheRoot invalidates action
  // bindings, so retrieve fresh actions on each setup instead of memoizing them.
  actions.current.source=gltf.animations.map(clip=>mixer.clipAction(clip).play());
  actions.current.review=(reviewGltf?.animations??[]).map(clip=>mixer.clipAction(clip).setEffectiveWeight(0).play());
  return()=>{mixer.stopAllAction();mixer.uncacheRoot(model);actions.current={source:[],review:[]};delete score.current.riggedPose;};
 },[mixer,model,gltf.animations,reviewGltf,score]);
 useEffect(()=>()=>geometry.dispose(),[geometry]);
 useFrame(()=>{
  if(!packet||!wrapper.current)return;
  if(active&&r.arrivedPose)return;
  if(!active)r.arrivedPose=false;
  if(active&&score.current.time<8){wrapper.current.visible=false;return;}
  const t=score.current.time,{meta,data,bones}=packet,frame=Math.min(meta.frames-1,Math.floor(Math.min(meta.duration,t)*meta.fps+1e-7));
  // The authored skeletal performance and its surface-constrained cord share
  // exactly the same 60 Hz pose sample. Mixing a continuously interpolated
  // hand with a separately interpolated route cuts chords through contacts.
  // The outgoing swing remains continuous once the hands have released.
  const locked=meta.choreographyVersion===2,at=locked?frame/meta.fps:Math.min(meta.duration,t),next=Math.min(meta.frames-1,frame+1),u=locked?0:at*meta.fps-frame,base=frame*meta.stride,z=next*meta.stride;
  const reviewWeight=packet.review?smooth(3.3,4.1,t):0;
  actions.current.source.forEach(action=>action.setEffectiveWeight(1-reviewWeight));actions.current.review.forEach(action=>action.setEffectiveWeight(reviewWeight));
  const {portrait,fit:baseFit,pitch:basePitch,offsetX,offsetY,offsetZ}=framing,pan=framing.downTrack[frame]+(framing.downTrack[next]-framing.downTrack[frame])*u;
  const panX=framing.xTrack?framing.xTrack[frame]+(framing.xTrack[next]-framing.xTrack[frame])*u:offsetX;
  const reviewFit=Math.min(viewport.width/.49,viewport.height/.275625),reviewPitch=Math.atan2(.035,1.1),fit=baseFit+(reviewFit-baseFit)*reviewWeight,pitch=basePitch+(reviewPitch-basePitch)*reviewWeight;
  const authoredY=offsetY-pan-(framing.fullTrajectory?0:viewport.height*portrait*.25*smooth(5.56,6.1,t));
  wrapper.current.scale.setScalar(fit);wrapper.current.rotation.x=pitch;wrapper.current.position.set(panX+(.01*reviewFit-panX)*reviewWeight,authoredY+(.01*Math.cos(reviewPitch)*reviewFit-authoredY)*reviewWeight,offsetZ+(.01*Math.sin(reviewPitch)*reviewFit-offsetZ)*reviewWeight);
  // AnimationMixer wraps at its endpoint. Hold the last authored pose explicitly.
  mixer.setTime(Math.min(6.1-1e-6,at));wrapper.current.updateWorldMatrix(true,true);
  if(score.current.capture&&stage.current){stage.current.dataset.handDebug=JSON.stringify({fit,time:mixer.time,duration:gltf.animations[0].duration,tracks:gltf.animations[0].tracks.slice(0,5).map(t=>t.name),bones:bones.map(b=>b.getWorldPosition(new Vector3()).toArray()),rigs:['ARM_Right_Hand','ARM_Left_Hand'].map(n=>model.getObjectByName(n)?.position.toArray())});}
  wrapper.current.visible=!active&&t<6.2;
  let offset=8;r.raw.length=0;
  for(let i=0;i<meta.contacts.length;i++){
   const c=meta.contacts[i],bit=1<<i;
   if(data[base]&bit)for(let k=0;k<c.count;k++){
    r.a.fromArray(data,base+offset+k*3);r.b.fromArray(data,z+offset+k*3);
    const reviewPoint=packet.review?.contacts[c.id]?.[k];
    if(reviewPoint){r.project.fromArray(reviewPoint);if(data[base+1]&bit)r.a.lerp(r.project,reviewWeight);if(data[z+1]&bit)r.b.lerp(r.project,reviewWeight);}
    if(data[base+1]&bit)r.a.applyMatrix4(bones[i].matrixWorld);else wrapper.current.localToWorld(r.a);
    if(data[z+1]&bit)r.b.applyMatrix4(bones[i].matrixWorld);else wrapper.current.localToWorld(r.b);
    const index=r.raw.length;r.raw.push((r.pool??=[])[index]??(r.pool[index]=new Vector3()));r.raw[index].copy(r.a).lerp(r.b,u);
   }
   offset+=c.count*3;
  }
  r.axle.fromArray(data,base+2);r.a.fromArray(data,z+2);r.axle.lerp(r.a,u);if(packet.review)r.axle.lerp(r.a.fromArray(packet.review.axle),reviewWeight);wrapper.current.localToWorld(r.axle);
  // Responsive safety: keep the moving body inside the frame while the existing
  // forearm ends continue beyond its edge. The available wound cord absorbs this
  // small framing adjustment; contact collars still follow the actual bones.
  const margin=.037*fit+viewport.height*.045,edgeBlend=smooth(.35,.85,t);
  if(!framing.fullTrajectory){
   r.axle.x+=(Math.max(-viewport.width/2+margin,Math.min(viewport.width/2-margin,r.axle.x))-r.axle.x)*edgeBlend;
   r.axle.y+=(Math.max(-viewport.height/2+margin,Math.min(viewport.height/2-margin,r.axle.y))-r.axle.y)*edgeBlend;
  }
  r.pose.axle.copy(r.axle);r.pose.scale=fit;r.pose.quaternion.copy(r.startQ);r.pose.spin=data[base+5]+(data[z+5]-data[base+5])*u;
  let routed=0;for(let i=1;i<r.raw.length;i++)routed+=r.raw[i].distanceTo(r.raw[i-1]);routed+=r.raw.at(-1).distanceTo(r.axle);
  r.metres=routed/fit;r.reserve=packet.meta.totalCordLength-r.metres;
  // Framing adjustments pay cord out of the same calibrated reserve. They
  // must also change axle winding, rather than stretching the visible strand.
  r.pose.spin-=(r.metres-(data[base+6]+(data[z+6]-data[base+6])*u))/.0039;
  if(t>6.1){
   const v=Math.min(1,(t-6.1)/1.9),e=smooth(6.1,8,t);
   r.endQ.copy(arrival.quaternion);const endScale=arrival.scale;r.end.copy(arrival.axle);
   r.start.copy(r.axle);
   const last=(meta.frames-1)*meta.stride,previous=last-meta.stride;
   r.a.fromArray(data,previous+2);wrapper.current.localToWorld(r.a);
   // Include the authored framing motion in the outgoing world velocity.
   // Source-space subtraction alone loses the camera-wrapper pan derivative.
   r.a.y+=framing.downTrack[meta.frames-1]-framing.downTrack[meta.frames-2]
     +(framing.fullTrajectory?0:viewport.height*portrait*.25*(smooth(5.56,6.1,6.1)-smooth(5.56,6.1,6.1-1/meta.fps)));
   if(framing.xTrack)r.a.x+=framing.xTrack[meta.frames-2]-framing.xTrack[meta.frames-1];
   if(!framing.fullTrajectory){r.a.x=Math.max(-viewport.width/2+margin,Math.min(viewport.width/2-margin,r.a.x));r.a.y=Math.max(-viewport.height/2+margin,Math.min(viewport.height/2-margin,r.a.y));}
   r.b.copy(r.start).sub(r.a).multiplyScalar(meta.fps);
   // Match the source trajectory's terminal velocity, then arrive with zero
   // velocity. Growth/tilt have their own smooth, stationary endpoints.
   r.c1.copy(r.start).addScaledVector(r.b,1.9/3);r.c2.copy(r.end);
   r.pose.axle.copy(r.start).multiplyScalar((1-v)**3).addScaledVector(r.c1,3*(1-v)**2*v).addScaledVector(r.c2,3*(1-v)*v*v).addScaledVector(r.end,v**3);
   r.pose.scale=fit+(endScale-fit)*e;r.pose.quaternion.slerp(r.endQ,e);
   const initial=r.pose.spin;
   r.a.fromArray(data,previous+8);wrapper.current.localToWorld(r.a);r.b.fromArray(data,previous+2);wrapper.current.localToWorld(r.b);
   if(!framing.fullTrajectory){r.b.x=Math.max(-viewport.width/2+margin,Math.min(viewport.width/2-margin,r.b.x));r.b.y=Math.max(-viewport.height/2+margin,Math.min(viewport.height/2-margin,r.b.y));}
   const previousSpin=data[previous+5]-(r.a.distanceTo(r.b)/fit-data[previous+6])/.0039,velocity=(initial-previousSpin)*meta.fps,target=Math.round((initial+velocity*.95)/(Math.PI*2))*Math.PI*2;
   r.pose.spin=(2*v**3-3*v*v+1)*initial+(v**3-2*v*v+v)*1.9*velocity+(-2*v**3+3*v*v)*target;
  }
  score.current.riggedPose=r.pose;
  if(active&&t>=8){
   // The authored arrival has zero terminal linear/angular velocity. Seed the
   // solver with its exact approved rest particles before its first frame.
   score.current.introThreadState={points:arrival.cord.points.slice(),previous:arrival.cord.points.slice(),delta:0,time:8};
   r.arrivedPose=true;
  }
 },-2.5);
 useFrame(()=>{
  if(active){mesh.current.visible=false;outline.current.visible=false;if(score.current.capture&&stage.current&&r.lastCapture!==8){score.current.frames.push({t:8,model:score.current.modelInstance,...score.current.introModel});stage.current.dataset.trace=JSON.stringify(score.current.frames);r.lastCapture=8;}return;}
  if(!packet||!r.raw.length)return;const t=score.current.time;
  mesh.current.visible=!active;outline.current.visible=false;
  // The final point is the live model axle after its transform has been applied.
  r.raw.push(r.axle.copy(score.current.riggedAxle??r.pose.axle));
  if(packet.curve){
   const frame=Math.min(packet.meta.frames-1,Math.floor(Math.min(packet.meta.duration,t)*packet.meta.fps+1e-7)),base=frame*(COUNT+1)*4;
   for(let i=0;i<=COUNT;i++){
    const at=base+i*4,packed=packet.meta.renderCurve.packedNormals,tag=packet.curveTags[at+3],owner=packed?(tag&255)-1:packet.curve[at+3];r.centres[i].fromArray(packet.curve,at);
    if(owner>=0)r.centres[i].applyMatrix4(packet.bones[owner].matrixWorld);else wrapper.current.localToWorld(r.centres[i]);
    const extra=Math.max(0,viewport.height/size.height*.8-.00042*framing.fit);
    if(packed&&extra){
     r.project.set(((tag>>>8&255)-128)/127,((tag>>>16&255)-128)/127,((tag>>>24&255)-128)/127);const weight=r.project.length();
     if(weight){r.project.transformDirection(owner>=0?packet.bones[owner].matrixWorld:wrapper.current.matrixWorld).multiplyScalar(weight*extra);r.centres[i].add(r.project);}
    }
   }
  }else resample(r.raw,r.centres);
  // A released cord gains curvature before the outgoing swing; it is no
  // longer a taut line between a free end and the axle.
  const slack=.055*r.pose.scale*smooth(5.90,6.1,t);
  if(slack)for(let i=1;i<COUNT;i++)r.centres[i].y-=slack*Math.sin(Math.PI*i/COUNT);
  if(t>6.1){
   const e=smooth(6.1,8,t);
   r.a.copy(r.axle).sub(arrival.axle);
   for(let i=0;i<=COUNT;i++){r.b.copy(arrivalCord[i]).addScaledVector(r.a,smooth(0,1,i/COUNT));r.centres[i].lerp(r.b,e);}
  }
  r.centres[COUNT].copy(r.axle);
  // Near the housing the cord stays in the actual axle gap, beneath the
  // optical cover, regardless of the body's overall turn or axle spin.
  r.a.copy(AXLE).multiplyScalar(r.pose.scale).applyQuaternion(r.pose.quaternion);r.start.copy(r.axle).sub(r.a);
  r.normal.set(0,0,1).applyQuaternion(r.pose.quaternion);
  const rim=.06*r.pose.scale*.60;
  // The baked finger route already clears the housing during the trick.
  // Do not reproject its tail while a finger still owns a loop: that moves
  // validated contacts away from their skin and can cut through a finger.
  // Blend the axle-gap refinement in only after the final loop has slipped.
  const gapBlend=packet.meta.choreographyVersion===2?smooth(5.84,6.1,t):1;
  for(let i=0;i<COUNT;i++){r.a.copy(r.centres[i]).sub(r.start);const near=smooth(1.8*rim,rim,r.a.length()),tail=Math.max(0,Math.min(1,(i/COUNT-.72)/.28));r.centres[i].addScaledVector(r.normal,-r.a.dot(r.normal)*near*near*tail*tail*gapBlend);}
  if(t>6.1){
   const state=score.current.introThreadState??={points:new Float64Array((TOY.segments+1)*2),previous:new Float64Array((TOY.segments+1)*2),time:-1};
   if(state.time!==t){state.previous.set(state.points);(r.handoff??=Array.from({length:TOY.segments+1},()=>new Vector3()));resample(r.centres,r.handoff);for(let i=0;i<=TOY.segments;i++){state.points[i*2]=r.handoff[i].x/viewport.height;state.points[i*2+1]=r.handoff[i].y/viewport.height;}state.delta=state.time<0?0:t-state.time;state.time=t;}
  }
  // Include the released slack and final resting curve in length diagnostics,
  // rather than reporting the old taut source span during the handoff.
  let visibleLength=0;for(let i=1;i<=COUNT;i++)visibleLength+=r.centres[i].distanceTo(r.centres[i-1]);
  r.metres=visibleLength/r.pose.scale;r.reserve=packet.meta.totalCordLength-r.metres;
  if(score.current.capture&&r.lastCapture!==t){
   score.current.frames.push({t,model:score.current.modelInstance,...score.current.introModel,axle:r.axle.toArray(),visibleWorldLength:visibleLength,metres:r.metres,reserve:r.reserve,contacts:packet.data[Math.min(366,Math.floor(Math.min(t,6.1)*60))*packet.meta.stride]});
   if(score.current.frames.length>1200)score.current.frames.shift();r.lastCapture=t;
   if(score.current.frames.length%8===0&&stage.current)stage.current.dataset.trace=JSON.stringify(score.current.frames);
  }
  // Match the approved hero's 1.1 CSS-pixel rest radius before the handoff.
  // Scaling the cord with the growing model made it become a thick cable,
  // followed by a visible width reset when the interactive rope took over.
  const colour=smooth(CONFIG.colour.start,CONFIG.colour.end,t),loadingRadius=Math.max(viewport.height/size.height*.8,.00042*framing.fit),heroRadius=viewport.height/size.height*1.1,radius=loadingRadius+(heroRadius-loadingRadius)*smooth(6.1,8,t);
  stringShader.introWipe.value=colour;stringShader.introWidth.value=size.width*gl.getPixelRatio();
  outlineShader.thickness.value=viewport.height/size.height*.85;
  if(score.current.capture&&stage.current){stage.current.dataset.rendererInfo=JSON.stringify(score.current.rendererInfo);stage.current.dataset.renderMetrics=JSON.stringify(score.current.renderMetrics);}
  const p=geometry.attributes.position.array,n=geometry.attributes.normal.array;r.normal.set(0,0,1);
  for(let i=0;i<=COUNT;i++){
   r.tangent.copy(r.centres[Math.min(COUNT,i+1)]).sub(r.centres[Math.max(0,i-1)]).normalize();r.normal.addScaledVector(r.tangent,-r.normal.dot(r.tangent));if(r.normal.lengthSq()<1e-8)r.normal.set(0,1,0);r.normal.normalize();r.binormal.crossVectors(r.tangent,r.normal).normalize();
   for(let j=0;j<SIDES;j++){const angle=j/SIDES*Math.PI*2,k=(i*SIDES+j)*3;r.radial.copy(r.normal).multiplyScalar(Math.cos(angle)).addScaledVector(r.binormal,Math.sin(angle));r.a.copy(r.centres[i]).addScaledVector(r.radial,radius);r.a.toArray(p,k);r.radial.toArray(n,k);}
  }
  geometry.attributes.position.needsUpdate=true;geometry.attributes.normal.needsUpdate=true;
  const el=stage.current;if(el&&!active){el.style.backgroundColor=CONFIG.paper;el.style.setProperty('--intro-reveal',colour);el.style.setProperty('--home',smooth(7.5,8,t));el.style.setProperty('--progress',`${t/8*100}%`);el.dataset.time=t.toFixed(3);el.dataset.phase=t<1?'enter':t<3.75?'formation':t<4.65?'star-hold':t<5.56?'release':t<7.5?'swing':'arrival';el.dataset.modelInstance=score.current.modelInstance??'';el.dataset.contacts=packet.meta.contacts.filter((c,i)=>packet.data[Math.min(366,Math.floor(Math.min(t,6.1)*60))*packet.meta.stride]&(1<<i)).map(c=>c.id).join(',');el.dataset.axle=score.current.projection?.axle.join(',')??'';el.dataset.stringEnd=el.dataset.axle;}
 },-1.5);
 return <><group ref={wrapper}><primitive object={model} dispose={null}/></group><mesh ref={outline} geometry={geometry} frustumCulled={false} visible={false} renderOrder={-1}><meshBasicMaterial color={CONFIG.blue} transparent opacity={0} depthWrite={false} toneMapped={false} onBeforeCompile={expandOutline}/></mesh><mesh ref={mesh} geometry={geometry} frustumCulled={false} visible={false}><meshBasicMaterial color={CONFIG.blue} toneMapped={false} onBeforeCompile={applyStringWipe}/></mesh></>;
}
