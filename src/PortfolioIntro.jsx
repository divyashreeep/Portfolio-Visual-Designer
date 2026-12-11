import { Suspense, useCallback, useEffect, useRef, useState, Component } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import gsap from 'gsap';
import { YoyoModel } from './YoyoModel.jsx';
import { CONFIG } from './choreography.js';
import {HomeHero} from './hero/HomeHero.jsx';
import {DisplayLab} from './display/DisplayLab.jsx';
import {HeroThread,createHeroController} from './hero/HeroThread.jsx';
import {ToyLab} from './hero/ToyLab.jsx';
import {RiggedLoading} from './RiggedLoading.jsx';
import {ReviewRecorder} from './dev/ReviewRecorder.jsx';
import {usePortalScroll} from './portal/usePortalScroll.js';
import './portal/portal.css';
class RenderBoundary extends Component {
  state={failed:false};static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed?<div className="render-error" role="status">The 3D introduction could not load.<button onClick={()=>location.reload()}>Try again</button><button onClick={this.props.onSkip}>Continue to portfolio</button></div>:this.props.children;}
}
function Playhead({score,timeline}){
  const invalidate=useThree(s=>s.invalidate);
  useEffect(()=>{score.current.invalidate=invalidate;return()=>{score.current.invalidate=null;};},[score,invalidate]);
  useFrame((_,delta)=>{
    if(score.current.playing&&timeline.current){
      const end=score.current.stage1Review?4.4:CONFIG.duration;
      timeline.current.time(Math.min(end,timeline.current.time()+(score.current.reviewCaptureStep??Math.min(delta,.05))*(score.current.rate??1)),false);
      if(score.current.stage1Review&&timeline.current.time()>=end)score.current.playing=false;
    }
  },-3);
  return null;
}
function RigFrame({meter,score}){
  const samples=useRef([]);
  useFrame((_,delta)=>{if(score.current.playing&&meter.current&&samples.current.length<150){
    samples.current.push(delta*1000);
    if(samples.current.length===150){const values=samples.current.slice(15).sort((a,b)=>a-b),mean=values.reduce((a,b)=>a+b,0)/values.length;
      meter.current.textContent=`Frame intervals: median ${values[Math.floor(values.length*.5)].toFixed(1)} ms · p95 ${values[Math.floor(values.length*.95)].toFixed(1)} ms · mean ${mean.toFixed(1)} ms (${values.length} frames, this browser)`;
    }
  }},-1);return null;
}
export default function PortfolioIntro(){
  const hero=useRef(null);if(!hero.current)hero.current=createHeroController();
  const stage=useRef(),meter=useRef(),flow=useRef();
  if(!hero.current.portal)hero.current.portal={progress:0,frame:null,restore:null};
  const [portalReady,setPortalReady]=useState(false);
  const onPortalReady=useCallback(()=>setPortalReady(true),[]);
  const recordReview=import.meta.env.DEV&&new URLSearchParams(location.search).has('record');
  const [reviewMovie,setReviewMovie]=useState(null);
  const score=useRef({time:0,playing:false,riggedLoading:true,stage1Review:import.meta.env.DEV&&new URLSearchParams(location.search).has('stage1')&&!new URLSearchParams(location.search).has('v2'),frames:[],capture:new URLSearchParams(location.search).has('capture')}),skipped=useRef(false),completed=useRef(false),timeline=useRef(),[ready,setReady]=useState(false),[finished,setFinished]=useState(false);
  const [reduced,setReduced]=useState(()=>matchMedia('(prefers-reduced-motion: reduce)').matches||new URLSearchParams(location.search).get('motion')==='reduced');
  const [handsReady,setHandsReady]=useState(false),[assetError,setAssetError]=useState('');
  const onReady=useCallback(()=>setReady(true),[]);
  const onHandsReady=useCallback(()=>setHandsReady(true),[]);
  const onHandsError=useCallback(message=>setAssetError(message),[]);
  const bypassIntro=reduced||new URLSearchParams(location.search).has('hero');
  useEffect(()=>{if(bypassIntro){score.current.riggedLoading=false;setHandsReady(true);}},[bypassIntro]);
  useEffect(()=>{if(finished&&stage.current){stage.current.style.backgroundColor=CONFIG.blue;stage.current.style.setProperty('--home','1');stage.current.dataset.time='8.000';}},[finished]);
  useEffect(()=>{const m=matchMedia('(prefers-reduced-motion: reduce)');const update=()=>setReduced(m.matches);m.addEventListener('change',update);return()=>m.removeEventListener('change',update);},[]);
  useEffect(()=>{
    if(!ready||!handsReady)return;
    const ctx=gsap.context(()=>{
      score.current.time=0;score.current.playing=false;
      stage.current.style.backgroundColor=CONFIG.paper;stage.current.style.setProperty('--home','0');
      stage.current.style.setProperty('--intro-reveal','0');
      setFinished(false);
      const tl=gsap.timeline({paused:true,defaults:{ease:'none'},onComplete:()=>{completed.current=true;score.current.playing=false;setFinished(true);}});
      timeline.current=tl;
      Object.entries(CONFIG.labels).forEach(([label,time])=>tl.addLabel(label,time));
      tl.to(score.current,{time:CONFIG.duration,duration:CONFIG.duration,ease:'none'},0);
      const seek=new URLSearchParams(location.search).get('time');
      if(seek!==null){tl.time(Math.min(CONFIG.duration,Math.max(0,Number(seek))));setFinished(Number(seek)>=CONFIG.duration);}
      else if(reduced||skipped.current||completed.current||new URLSearchParams(location.search).has('hero')){tl.progress(1);setFinished(true);}else score.current.playing=true;
      // Deliberate authoring hook for deterministic frame inspection and refinement.
      window.yoyoIntro={seek:(time)=>{score.current.playing=false;tl.time(Math.min(CONFIG.duration,Math.max(0,time)));setFinished(time>=CONFIG.duration);score.current.invalidate?.();},play:()=>{score.current.playing=true;setFinished(false);score.current.invalidate?.();},get time(){return score.current.time;}};
    },stage);
    return()=>{score.current.playing=false;ctx.revert();delete window.yoyoIntro;};
  },[ready,handsReady,reduced]);
  hero.current.portal.reduced=reduced;
  usePortalScroll({flow,stage,hero,enabled:finished&&portalReady,reduced});
  const skip=()=>{skipped.current=true;score.current.playing=false;timeline.current?.progress(1);score.current.time=CONFIG.duration;setFinished(true);score.current.invalidate?.();};
  const replay=()=>{if(reduced)return;skipped.current=false;completed.current=false;score.current.frames=[];score.current.projection=null;delete score.current.introThreadState;delete score.current.riggedPose;timeline.current?.pause().time(0);score.current.time=0;stage.current.style.backgroundColor=CONFIG.paper;stage.current.style.setProperty('--home','0');stage.current.style.setProperty('--intro-reveal','0');setFinished(false);score.current.playing=true;score.current.invalidate?.();};
  return <div ref={flow} className={'portal-flow'+(reduced?' portal-flow--reduced':'')}><main ref={stage} className={`stage ${finished?'arrived':''} ${new URLSearchParams(location.search).has('prototype')?'toy-prototype':''}`}>
    <div aria-hidden="true" style={{position:'absolute',inset:0,zIndex:0,pointerEvents:'none',background:CONFIG.blue,transform:'scaleX(var(--intro-reveal, 0))',transformOrigin:'left center'}}/>
    <RenderBoundary onSkip={skip}><Canvas style={{zIndex:2,pointerEvents:'none',touchAction:'auto'}} frameloop={finished?'demand':'always'} camera={CONFIG.camera} dpr={[1,CONFIG.dpr]} gl={{alpha:true,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:import.meta.env.DEV&&new URLSearchParams(location.search).has('portalCapture')}} onCreated={({gl})=>{gl.setClearAlpha(0);}}>
      <Playhead score={score} timeline={timeline}/><Suspense fallback={null}><YoyoModel score={score} onReady={onReady} hero={hero} onPortalReady={onPortalReady}/></Suspense><Suspense fallback={null}>{!bypassIntro&&<RiggedLoading score={score} stage={stage} onReady={onHandsReady} onError={onHandsError} active={finished}/>}</Suspense><RigFrame meter={meter} score={score}/><HeroThread controller={hero} score={score} reduced={reduced} active={finished}/>

      {recordReview&&<ReviewRecorder score={score} onCapture={setReviewMovie}/>}
    </Canvas></RenderBoundary>
    <HomeHero controller={hero} active={finished} reduced={reduced}/>
    {score.current.stage1Review&&!finished&&<p style={{position:'absolute',top:62,left:20,right:20,zIndex:20,color:CONFIG.blue,fontSize:12,pointerEvents:'none'}}>Local Stage 1 review: plays to the corrected star hold, then pauses for approval. Earlier throw remains V1. Skip intro opens the approved hero. Nothing deployed.</p>}
    {finished&&new URLSearchParams(location.search).has('displayLab')&&<DisplayLab/>}
    {finished&&new URLSearchParams(location.search).has('prototype')&&<ToyLab controller={hero}/>}
    {recordReview&&<aside style={{position:'absolute',top:64,left:20,zIndex:30,background:CONFIG.paper,color:CONFIG.blue,padding:8}}><button disabled={!ready||!handsReady} onClick={()=>{score.current.recordReview?.();replay();}}>Record 3D sequence</button>{reviewMovie&&<a href={reviewMovie} download="string-contact-v4-review.webm">Download 3D review</a>}</aside>}
    {!finished&&<div className="intro-controls"><span role="status">{assetError||((ready&&handsReady)?'A little play, before the work.':'Preparing a little play…')}</span><button onClick={skip}>Skip intro</button><i/></div>}
    {new URLSearchParams(location.search).has('debug')&&<output ref={meter} style={{position:'absolute',top:100,left:20,color:'#888',fontSize:12}}>Measuring frame intervals…</output>}
    {new URLSearchParams(location.search).has('inspect')&&<aside style={{position:'absolute',top:10,left:10,zIndex:20,background:'#F8F7F3',color:'#0000CC',padding:10,fontSize:14}}><label>Animation time <input aria-label="Animation time" type="number" defaultValue="0" min="0" max={CONFIG.duration} step="0.05" onChange={event=>{const t=Math.min(CONFIG.duration,Math.max(0,Number(event.target.value)));score.current.playing=false;timeline.current?.time(t);setFinished(t>=CONFIG.duration);score.current.invalidate?.();}}/></label><button onClick={replay}>Play from start</button><label> Playback speed <select aria-label="Playback speed" onChange={event=>{score.current.rate=Number(event.target.value);}}><option value="1">Normal</option><option value="0.5">Half speed</option></select></label></aside>}
    <section id="thinking-section" className="thinking-section" aria-labelledby="thinking-heading" aria-hidden="true">
      <h2 id="thinking-heading" className="thinking-heading"><span>But that's not</span>{' '}<span>where I started.</span></h2>
     <div className="thinking-copy">
      <p><em>Curiosity</em> has a funny way of taking me places. I started in <em>marketing</em>, wandered into <em>design</em>, and haven't quite stopped exploring since. The more I learn about <em>how people think</em>, what catches their attention and how things work, the more interesting <span className="thinking-ending">design becomes.</span></p>
     </div>
    </section>
    {import.meta.env.DEV&&finished&&new URLSearchParams(location.search).has('portalLab')&&<label className="portal-inspector">Portal progress <input aria-label="Portal progress" type="number" min="0" max="1" step=".001" defaultValue="0" onChange={e=>hero.current.portal.seek?.(Number(e.target.value))}/></label>}
  </main></div>;
}









