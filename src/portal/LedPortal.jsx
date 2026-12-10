import {useEffect,useMemo,useRef} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {PlaneGeometry,ShaderMaterial,Vector2,Vector3,Quaternion,Euler} from 'three';
import {phase,portalTracks,screenVideoScale} from './portalMath.js';
import {VIDEO_ALPHA_GLSL} from '../display/alphaVideo.js';

const RADIUS=.02439;
const vertexShader='varying vec2 portalUv; void main(){portalUv=uv;gl_Position=vec4(position.xy,0.0,1.0);}';
const fragmentShader=`uniform sampler2D portalVideo;uniform float portalLayout;uniform vec2 portalScale;uniform vec2 portalCenter;uniform vec2 portalEdge;uniform vec2 portalOffset;varying vec2 portalUv;
${VIDEO_ALPHA_GLSL}
void main(){vec2 uv=(portalUv+portalOffset-.5)*portalScale+.5+portalCenter;vec2 d=min(uv,1.0-uv);vec2 feather=smoothstep(vec2(0.0),portalEdge,d);vec4 color=sampleDisplayVideo(portalVideo,uv,portalLayout);gl_FragColor=vec4(color.rgb,color.a*feather.x*feather.y);}`;

export function LedPortal({model,display,hero,onReady}){
 const {camera,gl,invalidate,get}=useThree(),ready=useRef(false),quad=useRef();
 const runtime=useMemo(()=>({start:null,active:false,point:new Vector3(),q:new Quaternion().setFromEuler(new Euler(0,Math.PI,0)),resolution:new Vector2(),screen:new Vector2(),baseFit:new Vector2(),root:null,frameSamples:[],debug:import.meta.env.DEV&&new URLSearchParams(location.search).has('portalLab')}),[]);
 const geometry=useMemo(()=>new PlaneGeometry(2,2),[]);
 const material=useMemo(()=>new ShaderMaterial({vertexShader,fragmentShader,transparent:true,toneMapped:false,depthTest:false,depthWrite:false,uniforms:{portalVideo:{value:null},portalLayout:{value:0},portalScale:{value:new Vector2(1,1)},portalCenter:{value:new Vector2()},portalEdge:{value:new Vector2()},portalOffset:{value:new Vector2()}}}),[]);
 useEffect(()=>{
  const portal=hero.current.portal,face=model.getObjectByName('RY8_Front_Face_Glass');
  const cover=model.getObjectByName('RY8_Front_Optical_Cover'),coverOriginal=cover.material,coverMaterial=coverOriginal.clone();cover.material=coverMaterial;
  const restore=()=>{
   if(!runtime.active)return;runtime.active=false;
   const thread=runtime.start?.thread;
   if(thread){thread.mesh.position.set(0,0,0);thread.mesh.visible=true;thread.mesh.material.opacity=thread.opacity;thread.mesh.material.transparent=thread.transparent;thread.mesh.material.depthWrite=thread.depthWrite;thread.mesh.material.needsUpdate=true;}
   runtime.start=null;
   if(runtime.root)runtime.root.visible=true;
   camera.zoom=1;camera.updateProjectionMatrix();cover.visible=true;coverMaterial.opacity=coverOriginal.opacity;
   if(coverMaterial.transparent!==coverOriginal.transparent){coverMaterial.transparent=coverOriginal.transparent;coverMaterial.depthWrite=coverOriginal.depthWrite;coverMaterial.needsUpdate=true;}
   const d=display.current;if(d){d.updateFit();d.uniforms.yoyoPortalScreenMix.value=0;d.uniforms.yoyoPortalLinear.value=0;}
   if(quad.current)quad.current.visible=false;hero.current.wake=true;
   const state=get();state.setSize(state.size.width,state.size.height,state.size.top,state.size.left);invalidate();
  };
  portal.restore=restore;portal.invalidate=invalidate;
  portal.frame=({root,spin,camera,size,threadMesh})=>{
   const d=display.current;if(!d)return;
   const p=portal.progress,t=portalTracks(p,portal.reduced);runtime.root=root;
   if(!runtime.start){
    runtime.start={position:root.position.clone(),rotation:root.quaternion.clone(),scale:root.scale.x,spin:spin.rotation.z};
    if(threadMesh){
     const positions=threadMesh.geometry.attributes.position,anchor=new Vector3();
     for(let i=positions.count-6;i<positions.count;i++)anchor.add(runtime.point.fromBufferAttribute(positions,i));anchor.divideScalar(6);
     const local=anchor.clone();root.worldToLocal(local);
     runtime.start.thread={mesh:threadMesh,anchor,local,opacity:threadMesh.material.opacity,transparent:threadMesh.material.transparent,depthWrite:threadMesh.material.depthWrite};
     threadMesh.material.transparent=true;threadMesh.material.depthWrite=false;threadMesh.material.needsUpdate=true;
    }
    hero.current.cancel?.();hero.current.gesture=null;runtime.active=true;
   }
   const from=runtime.start;
   const align=t.reduced?0:t.align;
   root.position.copy(from.position).multiplyScalar(1-align);root.quaternion.copy(from.rotation).slerp(runtime.q,align);root.scale.setScalar(from.scale);
   const spinEnd=Math.round(from.spin/(Math.PI*2))*Math.PI*2;spin.rotation.z=from.spin+(spinEnd-from.spin)*align;
   root.visible=true;root.updateWorldMatrix(true,true);camera.zoom=1;camera.updateProjectionMatrix();
   if(from.thread){const thread=from.thread;root.localToWorld(runtime.point.copy(thread.local));thread.mesh.position.copy(runtime.point).sub(thread.anchor);thread.mesh.material.opacity=thread.opacity*(t.reduced?1:1-phase(p,0,.14));thread.mesh.visible=t.reduced?p<.5:p<.14;}
   const center=runtime.point.set(0,0,0);face.localToWorld(center);
   const distance=camera.position.z-center.z;
   const worldH=2*Math.tan(camera.fov*Math.PI/360)*distance;
   const faceDiameter=2*RADIUS*from.scale*size.height/worldH;
   const zoomTarget=1.08*Math.hypot(size.width,size.height)/faceDiameter;
   camera.zoom=t.reduced?1:Math.exp(Math.log(Math.max(1,zoomTarget))*t.zoom);camera.updateProjectionMatrix();
   const circleDiameter=faceDiameter*camera.zoom;
   const startDiameter=2*RADIUS*from.scale*size.height/(2*Math.tan(camera.fov*Math.PI/360)*(camera.position.z-from.scale*.01758));
   const creativeBoost=.15+.03*Math.max(0,Math.min(1,(size.height-720)/180));
   const enlargement=1+creativeBoost*(t.reduced?1:phase(p,.84,1));
   const wantedDiameter=(startDiameter+(Math.min(size.width,size.height)-startDiameter)*t.art)*Math.min(enlargement,size.width*.98/(Math.min(size.width,size.height)*d.config.videoScale));
   runtime.baseFit.set(1,d.logicalVideoWidth/d.logicalVideoHeight).divideScalar(d.config.videoScale);
   d.uniforms.yoyoVideoScale.value.copy(runtime.baseFit).multiplyScalar(Math.max(1,circleDiameter/Math.max(1,wantedDiameter)));
   const fit=screenVideoScale(size.width,size.height,wantedDiameter,d.config.videoScale,d.logicalVideoWidth/d.logicalVideoHeight);
   runtime.screen.fromArray(fit);gl.getDrawingBufferSize(runtime.resolution);
   d.uniforms.yoyoPortalScale.value.copy(runtime.screen);d.uniforms.yoyoPortalResolution.value.copy(runtime.resolution);
   d.uniforms.yoyoPortalScreenMix.value=t.reduced?0:t.screen;d.uniforms.yoyoPortalLinear.value=t.reduced?0:t.linear;
   if(!t.reduced&&p>.36&&!coverMaterial.transparent){coverMaterial.transparent=true;coverMaterial.depthWrite=false;coverMaterial.needsUpdate=true;}
   coverMaterial.opacity=coverOriginal.opacity*(t.reduced?1:1-phase(p,.36,.73));cover.visible=t.reduced||p<.73;
   const flat=t.reduced?p>=.5:t.flat;root.visible=!flat;quad.current.visible=flat;
   portal.updateNavigation?.(circleDiameter,flat);
   portal.flat=flat;portal.circleDiameter=circleDiameter;portal.wantedDiameter=wantedDiameter;
   portal.modelUuid=model.uuid;portal.textureUuid=d.texture?.uuid;
   if(hero.current.surface){const e=hero.current.surface;e.dataset.portalCircle=circleDiameter.toFixed(2);e.dataset.portalFlat=String(flat);e.dataset.portalTexture=d.texture?.uuid||'';e.dataset.portalZoom=camera.zoom.toFixed(5);e.dataset.portalObjectDiameter=(wantedDiameter*.87).toFixed(2);}
  };
  return()=>{restore();portal.frame=null;delete portal.restore;cover.material=coverOriginal;coverMaterial.dispose();};
 },[model,display,hero,camera,gl,invalidate,get,runtime]);
 useFrame(({size},delta)=>{
  const d=display.current,p=hero.current.portal;
  if(d?.mix>=.999&&!ready.current){ready.current=true;onReady?.();}
  if(!d)return;
  if(runtime.debug&&p.progress>0&&runtime.frameSamples.length<400){
   runtime.frameSamples.push(delta*1000);const n=runtime.frameSamples.length;
   if(n%60===0||n===400){const values=runtime.frameSamples.slice(10).sort((a,b)=>a-b),mean=values.reduce((a,b)=>a+b,0)/values.length;
    hero.current.surface.dataset.portalPerformance=JSON.stringify({frames:values.length,medianMs:values[Math.floor(values.length*.5)],p95Ms:values[Math.floor(values.length*.95)],rafFps:1000/mean,lastPassCalls:gl.info.render.calls,lastPassTriangles:gl.info.render.triangles,geometries:gl.info.memory.geometries,textures:gl.info.memory.textures,dpr:gl.getPixelRatio(),videoQuality:d.getState().videoQuality});
   }
  }
  material.uniforms.portalVideo.value=d.texture||d.fallback;
  material.uniforms.portalLayout.value=d.alphaLayout;
  material.uniforms.portalScale.value.copy(runtime.screen);
  material.uniforms.portalCenter.value.copy(d.uniforms.yoyoVideoCenter.value);
  material.uniforms.portalEdge.value.copy(d.uniforms.yoyoVideoEdge.value);
  material.uniforms.portalOffset.value.set(0,18/Math.max(1,size.height)*(p.reduced?1:phase(p.progress,.84,1)));
  if(!p.progress)quad.current.visible=false;
 },-1);
 useEffect(()=>()=>{geometry.dispose();material.dispose()},[geometry,material]);
 return <mesh ref={quad} geometry={geometry} material={material} visible={false} frustumCulled={false} renderOrder={10000}/>;
}
