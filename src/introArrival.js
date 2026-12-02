import {Vector3,Quaternion,Euler} from 'three';
import {heroLayout,restingRope,TOY} from './hero/HeroPhysics.js';

const AXLE=new Vector3(.0039,.0003,0);
// The destination is the existing interactive hero, including its axle plane.
// Legacy intro framing is not the same composition and must not initialize it.
export function heroArrival(width,height,worldHeight){
 const layout=heroLayout(width,height),quaternion=new Quaternion().setFromEuler(new Euler(.03,Math.PI+.62,.03));
 const scale=layout.diameter*worldHeight/.06,offset=AXLE.clone().multiplyScalar(scale).applyQuaternion(quaternion);
 const axle=new Vector3(layout.x*worldHeight+offset.x,layout.y*worldHeight+offset.y,0);
 const root=axle.clone().sub(offset),cord=restingRope([axle.x/worldHeight,axle.y/worldHeight],layout.aspect);
 return{layout,quaternion,scale,axle,root,cord};
}

// Preserve the approved hero's two smoothing passes and Catmull-Rom sampling.
// This produces the same curve before the physics renderer takes ownership.
export function sampleArrivalCord(arrival,worldHeight,count,out){
 const n=TOY.segments,p=arrival.cord.points.slice(),scratch=p.slice();
 for(let pass=0;pass<2;pass++){scratch.set(p);for(let i=1;i<n;i++)for(let axis=0;axis<2;axis++)p[i*2+axis]=scratch[i*2+axis]*.5+(scratch[(i-1)*2+axis]+scratch[(i+1)*2+axis])*.25;}
 for(let i=0;i<=count;i++){
  const u=i/count*n,k=Math.min(n-1,Math.floor(u)),t=u-k,a=Math.max(0,k-1),b=k,c=k+1,d=Math.min(n,k+2),t2=t*t,t3=t2*t;
  const value=axis=>.5*(2*p[b*2+axis]+(-p[a*2+axis]+p[c*2+axis])*t+(2*p[a*2+axis]-5*p[b*2+axis]+4*p[c*2+axis]-p[d*2+axis])*t2+(-p[a*2+axis]+3*p[b*2+axis]-3*p[c*2+axis]+p[d*2+axis])*t3);
  (out[i]??=new Vector3()).set(value(0)*worldHeight,value(1)*worldHeight,0);
 }
 out[count].copy(arrival.axle);return out;
}
