// One clock for the approved headline turn and the display's closing-eye reveal.
export const HEADLINE_TIMING={flip:3,turn:1.15,stagger:.1,end:4.25};
const smooth=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)};
export function displayReveal(progress,reduced=false){
 const p=Math.max(0,Math.min(1,progress));
 return {mix:smooth((p-.18)/.82),eyeOpen:reduced?1:1-smooth(p/.22)};
}
