import {useEffect,useRef} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {CONFIG} from '../sceneConfig.js';

// Development-only capture of the existing 3D timeline. The recorder owns the
// normal R3F render call while mounted; it adds no RAF or animation controller.
// HTML typography/controls are intentionally excluded from this cord review.
export function ReviewRecorder({score,onCapture}){
 const {gl,scene,camera}=useThree(),runtime=useRef({});
 useEffect(()=>{
  const r=runtime.current;
  score.current.recordReview=()=>{
   if(r.recorder?.state==='recording')return;
   const canvas=document.createElement('canvas');canvas.width=gl.domElement.width;canvas.height=gl.domElement.height;
   r.canvas=canvas;r.context=canvas.getContext('2d');r.stream=canvas.captureStream(0);r.track=r.stream.getVideoTracks()[0];r.chunks=[];r.stopping=false;r.frames=0;
   const type=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));
   const recorder=new MediaRecorder(r.stream,{mimeType:type,videoBitsPerSecond:10000000});r.recorder=recorder;
   score.current.reviewCaptureStep=1/60;
   recorder.ondataavailable=event=>{if(event.data.size)r.chunks.push(event.data);};
   recorder.onstop=()=>{
    delete score.current.reviewCaptureStep;
    document.querySelector('main').dataset.recordedFrameCount=String(r.frames);
    if(r.url)URL.revokeObjectURL(r.url);
    r.url=URL.createObjectURL(new Blob(r.chunks,{type:recorder.mimeType}));
    onCapture(r.url);r.stream.getTracks().forEach(track=>track.stop());r.canvas=null;
   };
   recorder.start(250);onCapture(null);
  };
  return()=>{
   delete score.current.recordReview;
   delete score.current.reviewCaptureStep;
   if(r.recorder?.state==='recording'){r.recorder.onstop=null;r.recorder.stop();}
   r.stream?.getTracks().forEach(track=>track.stop());if(r.url)URL.revokeObjectURL(r.url);
  };
 },[gl,score,onCapture]);
 useFrame(()=>{
  gl.render(scene,camera);
  const r=runtime.current;if(r.recorder?.state!=='recording'||!r.canvas)return;
  const {width,height}=r.canvas,t=score.current.time,{start,end}=CONFIG.colour;
  const u=Math.max(0,Math.min(1,(t-start)/(end-start))),wipe=u*u*(3-2*u),context=r.context;
  context.fillStyle=CONFIG.paper;context.fillRect(0,0,width,height);
  context.fillStyle=CONFIG.blue;context.fillRect(0,0,width*wipe,height);context.drawImage(gl.domElement,0,0,width,height);
  r.track.requestFrame();r.frames++;
  if(t>=CONFIG.duration&&!r.stopping){r.stopping=true;queueMicrotask(()=>{if(r.recorder.state==='recording')r.recorder.stop();});}
 },1);
 return null;
}
