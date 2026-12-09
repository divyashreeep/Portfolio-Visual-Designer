import {useLayoutEffect} from 'react';
import gsap from 'gsap';
import {ScrollTrigger} from 'gsap/ScrollTrigger';
gsap.registerPlugin(ScrollTrigger);

export function usePortalScroll({flow,stage,hero,enabled,reduced}){
 useLayoutEffect(()=>{
  if(!enabled)return;
  const portal=hero.current.portal,element=stage.current;
  const nav=element.querySelector('.hero-nav'),section=element.querySelector('.thinking-section');
  let live=true,checkpoint=null;
  const beforeResize=()=>{checkpoint=portal.progress};
  addEventListener('resize',beforeResize,{passive:true});
  const ctx=gsap.context(()=>{
   const update=()=>{
    const p=portal.progress,leaving=reduced?p>=.5:p>.001;
    if(reduced)element.querySelectorAll('.hero-heading-top,.hero-heading-bottom,.hero-nav').forEach(e=>e.style.visibility=leaving?'hidden':'');
    element.dataset.portalProgress=p.toFixed(6);
    if(nav)nav.inert=leaving;
    if(hero.current.surface)hero.current.surface.style.pointerEvents=leaving?'none':'';
    if(hero.current.cue)hero.current.cue.style.visibility=leaving?'hidden':'';
    section?.setAttribute('aria-hidden',p<(reduced?.5:.84)?'true':'false');
    element.querySelector('.hero-headline')?.setAttribute('aria-hidden',leaving?'true':'false');
    portal.invalidate?.();hero.current.invalidate?.();
   };
   const timeline=gsap.timeline({scrollTrigger:{id:'led-portal',trigger:flow.current,pin:element,
    start:'top top',end:()=>'+='+Math.round(innerHeight*(reduced?1:3.5)),
    scrub:reduced?true:.35,invalidateOnRefresh:true,anticipatePin:1,
    onRefresh(self){if(checkpoint!==null){self.scroll(self.start+checkpoint*(self.end-self.start));checkpoint=null;}}
   }});
   timeline.fromTo(portal,{progress:0},{progress:1,duration:1,ease:'none',onUpdate:update},0);
   // Only the exiting hero's existing elements move. Their own animation stays intact.
   if(!reduced){
    timeline.fromTo('.hero-heading-top',{y:0},{y:()=>-innerHeight*.6,duration:.22,ease:'power2.inOut'},0);
    timeline.fromTo('.hero-heading-bottom',{y:0},{y:()=>innerHeight*.6,duration:.22,ease:'power2.inOut'},0);
    timeline.fromTo('.hero-nav',{y:0},{y:()=>innerHeight*.3,duration:.22,ease:'power2.inOut'},0);
   }
   portal.seek=p=>{const st=timeline.scrollTrigger;st.scroll(st.start+Math.max(0,Math.min(1,p))*(st.end-st.start));ScrollTrigger.update();};
   if(import.meta.env.DEV&&new URLSearchParams(location.search).has('portalLab'))window.yoyoPortal={seek:portal.seek};
   update();
  },element);
  document.fonts.ready.then(()=>{if(live)ScrollTrigger.refresh()});
  return()=>{live=false;removeEventListener('resize',beforeResize);ctx.revert();portal.progress=0;portal.restore?.();element.querySelector('.hero-headline')?.removeAttribute('aria-hidden');delete portal.seek;if(window.yoyoPortal)delete window.yoyoPortal;element.querySelectorAll('.hero-heading-top,.hero-heading-bottom,.hero-nav').forEach(e=>e.style.visibility='');if(nav)nav.inert=false;if(hero.current.surface)hero.current.surface.style.pointerEvents='';if(hero.current.cue)hero.current.cue.style.visibility='';};
 },[flow,stage,hero,enabled,reduced]);
}
