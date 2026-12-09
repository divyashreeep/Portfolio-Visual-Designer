export const clamp01=v=>Math.max(0,Math.min(1,v));
export const ease=v=>{v=clamp01(v);return v*v*v*(v*(v*6-15)+10)};
export const phase=(p,a,b)=>ease((p-a)/(b-a));
export function portalTracks(p,reduced=false){
 p=clamp01(p);
 return {align:phase(p,0,.28),zoom:phase(p,.15,.73),art:phase(p,0,.73),
  screen:phase(p,.38,.73),linear:phase(p,.1,.55),flat:p>=.84,
  // Reduced motion uses a stable composition rather than a large optical zoom.
  reduced,progress:p};
}
export function screenVideoScale(width,height,diameter,videoScale,aspect){
 const videoWidth=Math.max(1,diameter*videoScale);
 return [width/videoWidth,height/videoWidth*aspect];
}
