import gsap from 'gsap';
import {ScrollToPlugin} from 'gsap/ScrollToPlugin';

gsap.registerPlugin(ScrollToPlugin);

// Scroll the existing pin; never animate a second copy of its scene progress.
export function attachThinkingNavigation({portal,timeline,element,reduced}){
 let scrollTween=null;
 const stop=()=>{
  portal.aboutRequested=false;
  const current=scrollTween;scrollTween=null;
  if(current){current.kill();element.dataset.aboutNavigation='cancelled';}
 };
 const sync=()=>{
  const st=timeline.scrollTrigger;
  st.update();
  // Follow the authoritative scroll position without a second scrub lag while
  // navigating. The original .35s scrub remains unchanged for manual scrolling.
  if(!reduced)st.getTween()?.progress(1);
 };
 const navigate=()=>{
  stop();
  // Focusing a link inside overflow:hidden can scroll the pinned element
  // independently of the document. Navigate the document, not that viewport.
  element.scrollTop=0;element.scrollLeft=0;
  const st=timeline.scrollTrigger;
  const destination=Math.min(Math.ceil(st.end),ScrollToPlugin.max(window));
  const distance=Math.abs(destination-st.scroll());
  element.dataset.aboutDestination=String(destination);
  const finish=()=>{
   scrollTween=null;element.scrollTop=0;element.scrollLeft=0;st.scroll(destination);sync();
   element.dataset.aboutNavigation='complete';
  };
  if(reduced||distance<1){finish();return;}
  element.dataset.aboutNavigation='active';
  scrollTween=gsap.to(window,{
   duration:gsap.utils.clamp(.55,1.6,distance/Math.max(1,innerHeight)*.45),
   ease:'power2.inOut',scrollTo:{y:destination,autoKill:true,onAutoKill:stop},
   onUpdate:sync,onComplete:finish
  });
 };
 const key=e=>{if(/^(ArrowUp|ArrowDown|PageUp|PageDown|Home|End| |Escape)$/.test(e.key))stop();};
 const retarget=()=>{if(scrollTween)navigate();};
 const prepareRefresh=()=>{
  if(!scrollTween)return;
  const current=scrollTween;scrollTween=null;current.kill();
  portal.aboutRequested=true;
 };
 for(const name of ['wheel','touchstart','pointerdown'])window.addEventListener(name,stop,{passive:true});
 window.addEventListener('keydown',key);
 portal.navigateToAbout=navigate;portal.cancelAboutNavigation=stop;portal.retargetAboutNavigation=retarget;portal.prepareAboutRefresh=prepareRefresh;
 // Queued hero-entry requests are consumed by the existing onRefresh callback,
 // after ScrollTrigger has measured its real pin range.
 return()=>{
  stop();
  for(const name of ['wheel','touchstart','pointerdown'])window.removeEventListener(name,stop);
  window.removeEventListener('keydown',key);
  if(portal.navigateToAbout===navigate)delete portal.navigateToAbout;
  if(portal.cancelAboutNavigation===stop)delete portal.cancelAboutNavigation;
  if(portal.retargetAboutNavigation===retarget)delete portal.retargetAboutNavigation;
  if(portal.prepareAboutRefresh===prepareRefresh)delete portal.prepareAboutRefresh;
  delete element.dataset.aboutDestination;delete element.dataset.aboutNavigation;
 };
}
