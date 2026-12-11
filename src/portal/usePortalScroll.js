import {useLayoutEffect} from 'react';
import gsap from 'gsap';
import {ScrollTrigger} from 'gsap/ScrollTrigger';
import {phase} from './portalMath.js';
import {attachThinkingNavigation} from './thinkingNavigation.js';
gsap.registerPlugin(ScrollTrigger);

export function usePortalScroll({flow,stage,hero,enabled,reduced}){
 useLayoutEffect(()=>{
  if(!enabled)return;
  const portal=hero.current.portal,element=stage.current;
  const nav=element.querySelector('.hero-nav'),section=element.querySelector('.thinking-section');
  const copy=section?.querySelector('.thinking-copy');
  // Reserve the existing section's mobile reading area after the pin ends.
  // Fixed/pinned overflow alone does not extend the document's scroll range.
  const reserveCopy=()=>{if(copy)flow.current.style.setProperty('--thinking-tail',copy.getBoundingClientRect().height+'px');};
  const copyObserver=new ResizeObserver(reserveCopy);if(copy)copyObserver.observe(copy);reserveCopy();
  let live=true,checkpoint=null,navNear=0,navFar=1,lastNavMix=-1,disposeNavigation;
  const navColor=gsap.utils.interpolate('#F8F7F3','#0000CC');
  // Measure only on setup/refresh, never in the renderer loop. The display is
  // centred before its white edge reaches the navigation.
  const measureNav=()=>{if(!nav)return;const r=nav.getBoundingClientRect(),s=element.getBoundingClientRect(),cx=s.left+s.width/2,cy=s.top+s.height/2;
   const distances=[Math.hypot(r.left-cx,r.top-cy),Math.hypot(r.right-cx,r.top-cy),Math.hypot(r.left-cx,r.bottom-cy),Math.hypot(r.right-cx,r.bottom-cy)];
   navNear=Math.min(...distances)-12;navFar=Math.max(...distances)+12;
  };
  portal.updateNavigation=(diameter,flat)=>{if(!nav)return;const mix=reduced?(flat?1:0):phase(diameter/2,navNear,navFar);if(Math.abs(mix-lastNavMix)<.001)return;lastNavMix=mix;nav.style.color=navColor(mix);};
  measureNav();
  const beforeResize=()=>{checkpoint=portal.progress;portal.prepareAboutRefresh?.();};
  addEventListener('resize',beforeResize,{passive:true});
  const ctx=gsap.context(()=>{
   const update=()=>{
    const p=portal.progress,leaving=reduced?p>=.5:p>.001;
    if(reduced)element.querySelectorAll('.hero-heading-top,.hero-heading-bottom').forEach(e=>e.style.visibility=leaving?'hidden':'');
    element.dataset.portalProgress=p.toFixed(6);
    if(p===0)portal.updateNavigation(0,false);
    if(hero.current.surface)hero.current.surface.style.pointerEvents=leaving?'none':'';
    if(hero.current.cue)hero.current.cue.style.visibility=leaving?'hidden':'';
    const thinkingVisible=p>=(reduced?.5:.84);
    section?.setAttribute('aria-hidden',thinkingVisible?'false':'true');
    element.dataset.thinkingVisible=String(thinkingVisible);
    element.querySelector('.hero-headline')?.setAttribute('aria-hidden',leaving?'true':'false');
    portal.invalidate?.();hero.current.invalidate?.();
   };
   const timeline=gsap.timeline({scrollTrigger:{id:'led-portal',trigger:flow.current,pin:element,
    start:'top top',end:()=>'+='+Math.round(innerHeight*(reduced?1:3.5)),
    scrub:reduced?true:.35,invalidateOnRefresh:true,anticipatePin:1,
    onRefresh(self){measureNav();if(checkpoint!==null){self.scroll(self.start+checkpoint*(self.end-self.start));checkpoint=null;}if(portal.aboutRequested)portal.navigateToAbout?.();else portal.retargetAboutNavigation?.();}
   }});
   timeline.fromTo(portal,{progress:0},{progress:1,duration:1,ease:'none',onUpdate:update},0);
   // Only the exiting hero's existing elements move. Their own animation stays intact.
   if(!reduced){
    timeline.fromTo('.hero-heading-top',{y:0},{y:()=>-innerHeight*.6,duration:.22,ease:'power2.inOut'},0);
    timeline.fromTo('.hero-heading-bottom',{y:0},{y:()=>innerHeight*.6,duration:.22,ease:'power2.inOut'},0);
   }
   portal.seek=p=>{const st=timeline.scrollTrigger;st.scroll(st.start+Math.max(0,Math.min(1,p))*(st.end-st.start));ScrollTrigger.update();};
   if(import.meta.env.DEV&&new URLSearchParams(location.search).has('portalLab'))window.yoyoPortal={seek:portal.seek};
   update();
   disposeNavigation=attachThinkingNavigation({portal,timeline,element,reduced});
  },element);
  document.fonts.ready.then(()=>{if(live)ScrollTrigger.refresh()});
  return()=>{live=false;disposeNavigation?.();copyObserver.disconnect();flow.current.style.removeProperty('--thinking-tail');removeEventListener('resize',beforeResize);ctx.revert();portal.progress=0;portal.restore?.();delete element.dataset.thinkingVisible;section?.setAttribute('aria-hidden','true');element.querySelector('.hero-headline')?.removeAttribute('aria-hidden');delete portal.seek;delete portal.updateNavigation;if(window.yoyoPortal)delete window.yoyoPortal;element.querySelectorAll('.hero-heading-top,.hero-heading-bottom').forEach(e=>e.style.visibility='');if(nav)nav.style.color='';if(hero.current.surface)hero.current.surface.style.pointerEvents='';if(hero.current.cue)hero.current.cue.style.visibility='';};
 },[flow,stage,hero,enabled,reduced]);
}
