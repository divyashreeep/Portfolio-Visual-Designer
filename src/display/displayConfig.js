import {HEADLINE_TIMING} from '../hero/heroReveal.js';
// Preload during the intro; the hero alone starts the one-way transition.
export const DISPLAY_CONFIG={videoSource:'/videos/creative-thinking-alpha.webm',alphaSources:{webm:'/videos/creative-thinking-alpha.webm',packed:'/videos/creative-thinking-alpha-packed.mp4'},heroDelaySeconds:HEADLINE_TIMING.flip,fit:'contain',loop:true,muted:true,
 // Fixed fit measured over all 193 source frames, including rings, planets and stars.
 // Margin is 6.5% of the display diameter, plus three source pixels of filter guard.
 videoScale:0.9230466607483339,videoCenter:[.012471655328798237,.0012755102040816202],videoBackground:'#ffffff',
 transitionSeconds:.7,gazeLimit:.00055,blinkMin:3.2,blinkMax:6.4};
