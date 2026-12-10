import assert from 'node:assert/strict';
import fs from 'node:fs';import crypto from 'node:crypto';
import {Group,Mesh,PlaneGeometry,MeshPhysicalMaterial,PerspectiveCamera,Texture} from 'three';
import {FaceExpression,videoUvScale} from '../src/display/FaceExpression.js';
import {HEADLINE_TIMING,displayReveal} from '../src/hero/heroReveal.js';
import {DISPLAY_CONFIG} from '../src/display/displayConfig.js';
import {YoyoDisplay} from '../src/display/YoyoDisplay.js';
import {chooseAlphaSource} from '../src/display/alphaVideo.js';

assert.equal(chooseAlphaSource(DISPLAY_CONFIG,'Mozilla Safari/605.1').layout,2);
assert.equal(chooseAlphaSource(DISPLAY_CONFIG,'Mozilla iPhone CriOS/125 Safari/605.1').layout,2);
assert.equal(chooseAlphaSource(DISPLAY_CONFIG,'Mozilla Chrome/125 Safari/537.36').layout,1);
assert.equal(chooseAlphaSource(DISPLAY_CONFIG,'Mozilla Firefox/125').layout,1);
assert.equal(chooseAlphaSource(DISPLAY_CONFIG,'Mozilla Chrome/125','packed').layout,2);
assert.equal(chooseAlphaSource({videoSource:'/ordinary.mp4'}).layout,0);

const expression=new FaceExpression(DISPLAY_CONFIG);let minimum=1;const intervals=[];let lastBlink=0,lastCount=0;
for(let i=0;i<60*90;i++){expression.step(1/60);minimum=Math.min(minimum,expression.open);if(expression.blinks!==lastCount){intervals.push(expression.time-lastBlink);lastBlink=expression.time;lastCount=expression.blinks;}assert(expression.gaze.every(v=>Math.abs(v)<=1));}
assert(minimum<.05);assert(expression.blinks>12&&expression.blinks<40);assert(new Set(intervals.map(v=>v.toFixed(1))).size>4,'Blink intervals must vary');assert(intervals.some(v=>v<.5),'Occasional double blink missing');
for(let i=0;i<120;i++)expression.step(1/60,{look:[100,-100],reason:'play',speed:3});assert(expression.gaze[0]<=1&&expression.gaze[1]>=-1);assert(expression.open<=1);
for(let i=0;i<120;i++)expression.step(1/60,{reduced:true});assert.equal(expression.open,1);
assert.deepEqual(videoUvScale(640,360,'cover'),[.5625,1]);assert.deepEqual(videoUvScale(640,360,'contain'),[1,640/360]);assert.deepEqual(videoUvScale(360,640,'contain'),[640/360,1]);

let now=0;globalThis.performance={now:()=>now};
let created=0;class FakeVideo extends EventTarget{constructor(){super();created++;this.paused=true;this.currentTime=0;this.readyState=4;this.duration=8.0416667;this.videoWidth=640;this.videoHeight=360;}load(){}pause(){this.paused=true}async play(){if(this.rejectPlay)throw Object.assign(new Error('blocked'),{name:'NotAllowedError'});this.paused=false}removeAttribute(name){delete this[name]}}
globalThis.window=new EventTarget();globalThis.document=Object.assign(new EventTarget(),{hidden:false,createElement:tag=>tag==='canvas'?{getContext:()=>({drawImage(){}})}:new FakeVideo()});globalThis.location={href:'http://localhost/'};
const model=new Group();model.rotation.y=Math.PI;
const pearl=new MeshPhysicalMaterial({roughness:.085,iridescence:.18,clearcoat:.32});pearl.map=new Texture();
const face=new Mesh(new PlaneGeometry(.04878,.04878),pearl);face.name='RY8_Front_Face_Glass';face.position.z=-.01758;model.add(face);
const rear=new Mesh(face.geometry,pearl);rear.name='RY8_Rear_Face_Glass';rear.position.z=.01758;model.add(rear);
for(const[side,x]of[['Left',.009],['Right',-.009]]){const eye=new Mesh(new PlaneGeometry(.01,.014),new MeshPhysicalMaterial());eye.name='RY8_Front_Eye_'+side;eye.position.set(x,.00075,-.017567);const white=new Group();white.name='original-white-highlight';eye.add(white);model.add(eye)}
for(const side of ['Left','Right']){const eye=model.getObjectByName('RY8_Front_Eye_'+side).clone(true);eye.name='RY8_Rear_Eye_'+side;eye.position.z=.017567;model.add(eye)}
model.updateMatrixWorld(true);const rearSnapshot=rear.matrix.clone();let invalidations=0;const display=new YoyoDisplay(model,()=>invalidations++,{...DISPLAY_CONFIG,videoSource:null});
assert.equal(created,0);assert.equal(display.setDisplayMode('video'),false);assert.equal(created,0,'No media request without a source');assert.equal(display.setVideoSource('http://['),false);
assert.notEqual(face.material,pearl);assert.equal(face.material.map,pearl.map);assert.notEqual(rear.material,pearl);assert.equal(rear.material.map,pearl.map);assert.equal(face.material.iridescence,pearl.iridescence);
const camera=new PerspectiveCamera(32,16/9,.1,100);camera.position.z=3;camera.updateMatrixWorld();const hero={sim:{mode:'rest',reduced:false,layout:{diameter:.6}},surface:{dataset:{}},projected:new Float32Array([150,650])};const frame=()=>{model.updateMatrixWorld(true);display.frame({delta:1/60,camera,size:{width:1280,height:720},hero,active:true})};
display.setVideoSource('/videos/future.webm');assert.equal(created,0,'Setting a URL must be lazy');await display.playVideo();const video=display.video;video.dispatchEvent(new Event('loadeddata'));for(let i=0;i<45;i++)frame();assert.equal(display.mix,1);assert(display.eyes.every(e=>!e.mesh.visible));assert.equal(rear.material.map,pearl.map);assert(rear.matrix.equals(rearSnapshot));
display.pauseVideo();assert(video.paused);display.returnToEyes();for(let i=0;i<45;i++)frame();assert.equal(display.mix,0);assert(display.eyes.every(e=>e.mesh.visible));assert.equal(rear.material.map,pearl.map);
display.setVideoSource('/missing.mp4');display.setDisplayMode('video');display.video.dispatchEvent(new Event('error'));for(let i=0;i<45;i++)frame();assert.equal(display.wantedMode,'eyes');assert(display.eyes.every(e=>e.mesh.visible));
display.setVideoSource('/valid.mp4');display.setDisplayMode('video');display.video.dispatchEvent(new Event('loadeddata'));display.video.rejectPlay=true;assert.equal(await display.playVideo(),false);assert.equal(display.status,'playback-blocked');
display.frame({delta:1/60,camera,size:{width:1280,height:720},hero,active:false});assert(display.eyes.every(e=>e.mesh.visible&&e.mesh.scale.equals(e.scale)));assert(display.eyeSurfaces.every(s=>s.live.equals(s.rest)),'Intro must receive neutral original artwork');
let disposed=false;display.texture.addEventListener('dispose',()=>disposed=true);display.dispose();assert(disposed);assert.equal(face.material,pearl);assert.equal(rear.material,pearl);const calls=invalidations;window.dispatchEvent(new Event('pointermove'));document.dispatchEvent(new Event('visibilitychange'));assert.equal(invalidations,calls,'Listeners leaked after disposal');

const timed=new YoyoDisplay(model,()=>invalidations++);assert.equal(timed.loadedSource,DISPLAY_CONFIG.videoSource,'Production source must preload in constructor');
timed.video.dispatchEvent(new Event('loadeddata'));assert(timed.ready);assert(timed.video.paused);assert.equal(timed.heroStartedAt,null);
const tick=active=>{model.updateMatrixWorld(true);timed.frame({delta:1/60,camera,size:{width:1280,height:720},hero,active})};
now=20000;tick(false);assert.equal(timed.heroStartedAt,null,'Intro time must not count');
hero.reveal={active:true,startedAt:now,time:0,progress:0};
await timed.playVideo();tick(true);assert.equal(timed.heroStartedAt,20000);assert.equal(timed.mix,0,'Prewarming must not reveal the video');
now=22999;hero.reveal.time=2.999;tick(true);assert(timed.eyes.filter(e=>e.rear).every(e=>e.mesh.position.equals(e.position)&&e.mesh.scale.equals(e.scale)),'Original rear eyes must be preserved during the hold');assert.equal(timed.mix,0);
now=23000;hero.reveal.time=3;tick(true);assert.equal(timed.mix,0);
hero.reveal.time=3.001;hero.reveal.progress=.001/1.25;tick(true);assert.equal(timed.transitionStartedAt,23000);assert(timed.eyes.filter(e=>e.rear).every(e=>e.mesh.scale.y<e.scale.y),'Closing eyes must start with the headline turn');
for(let frame=0;frame<=75;frame++){const p=frame/75;hero.reveal.progress=p;hero.reveal.time=HEADLINE_TIMING.flip+p*(HEADLINE_TIMING.end-HEADLINE_TIMING.flip);tick(true);assert.equal(timed.mix,displayReveal(p).mix,'Every rendered frame must use the master progress');}
hero.reveal.progress=.22;tick(true);assert(timed.eyes.every(e=>e.mesh.scale.y<=e.scale.y*.011),'Both sides must close before the video reveal');
hero.reveal.progress=.5;tick(true);const heldMix=timed.mix;for(let i=0;i<20;i++)tick(true);assert.equal(timed.mix,heldMix,'Independent delta/timers must not advance the reveal');
for(const surface of timed.eyeSurfaces){const shader={uniforms:{},vertexShader:'#include <begin_vertex>',fragmentShader:'#include <opaque_fragment>'};surface.material.onBeforeCompile(shader);assert.equal(shader.uniforms.yoyoVideoMix,timed.uniforms.yoyoVideoMix);assert.equal(shader.uniforms.yoyoVideo,timed.uniforms.yoyoVideo);assert.equal(surface.material.transparent,surface.original.transparent,'Optical cover must see artwork in the original opaque pass');}
hero.reveal.progress=1;hero.reveal.time=HEADLINE_TIMING.end;tick(true);assert.equal(timed.mix,1);assert(timed.eyes.every(e=>!e.mesh.visible));assert(timed.video.loop&&timed.video.muted&&timed.video.playsInline);
const shaders=timed.screens.map(screen=>{const shader={uniforms:{},vertexShader:'#include <uv_vertex>',fragmentShader:'#include <opaque_fragment>'};screen.material.onBeforeCompile(shader);return shader});
assert.equal(shaders[0].uniforms.yoyoVideo,shaders[1].uniforms.yoyoVideo);assert.equal(shaders[0].uniforms.yoyoVideoMix,shaders[1].uniforms.yoyoVideoMix);assert.equal(shaders[0].vertexShader,shaders[1].vertexShader,'Both assemblies use the same local UV basis');
assert.equal(timed.loopStartTexture,undefined,'Only the shared video texture should be allocated');
assert(!shaders[0].fragmentShader.includes('yoyoLoopStart'),'No still-frame hold or crossfade at wrap');
let observerCallback,observerDisconnected=false;globalThis.IntersectionObserver=class{constructor(fn){observerCallback=fn}observe(){}disconnect(){observerDisconnected=true}};
hero.surface.nodeType=1;tick(true);timed.video.currentTime=2;
observerCallback([{isIntersecting:false}]);tick(true);assert(timed.video.paused);assert.equal(timed.mix,1,'Suspension preserves the last visible frame');assert.equal(timed.playRequested,true);
observerCallback([{isIntersecting:true}]);tick(true);await Promise.resolve();assert(!timed.video.paused);assert.equal(timed.video.currentTime,2,'Visibility resume must not reset playback');
now=50000;tick(true);assert.equal(timed.mix,1,'Sequence must not return to eyes');
timed.pauseVideo();tick(true);assert.equal(timed.mix,1,'Paused frame must remain displayed');timed.dispose();assert(observerDisconnected);assert.equal(rear.material,pearl);
const packed=new YoyoDisplay(model,()=>{});packed.setVideoSource(DISPLAY_CONFIG.alphaSources.packed);packed.setDisplayMode('video');packed.video.videoWidth=3528;packed.video.videoHeight=1176;packed.video.dispatchEvent(new Event('loadeddata'));
assert.equal(packed.logicalVideoWidth,1764);assert.equal(packed.logicalVideoHeight,1176);assert.equal(packed.uniforms.yoyoVideoLayout.value,2);assert.equal(packed.uniforms.yoyoVideoScale.value.y/packed.uniforms.yoyoVideoScale.value.x,1.5,'Packed alpha must preserve native logical aspect');packed.dispose();
console.log('Timed transition passed: preload, hero-only 3s master hold, shared headline/blink/reveal progress, aspect preservation, looping flags and teardown.');

const hash=crypto.createHash('sha256').update(fs.readFileSync('public/assets/yoyo.glb')).digest('hex');assert.equal(hash,'4569cd13f2c304340d3fb79322411a87c54f457bd2a0200e9764c5bdd31d62a8');
fs.mkdirSync('qa/display',{recursive:true});fs.writeFileSync('qa/display/checks.json',JSON.stringify({blinks:expression.blinks,minimumOpenness:minimum,intervals,sourceHash:hash,bothScreens:true,preloadDuringIntro:true,heroDelaySeconds:DISPLAY_CONFIG.heroDelaySeconds,transitionSeconds:HEADLINE_TIMING.end-HEADLINE_TIMING.flip,sharedVideoTexture:true,resourceCleanup:true,autoplayRejectionHandled:true,invalidations},null,2));console.log('Display checks passed: both screen bindings, preserved blink pacing, aspect fitting, preload, error/autoplay handling, cleanup and source GLB integrity.');
