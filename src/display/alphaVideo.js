// One decoded stream: native VP9 RGBA, or native RGB + generated alpha packed
// side by side in H.264 for Safari/WebKit. No colour-key or CSS blending.
export function chooseAlphaSource(config,userAgent='',forced=''){
 if(!config.alphaSources)return {source:config.videoSource,layout:0};
 const webkit=/iP(?:hone|ad|od)/.test(userAgent)||(/Safari/.test(userAgent)&&!/(Chrome|Chromium|Edg|OPR|Android)/.test(userAgent));
 return forced==='packed'||(forced!=='webm'&&webkit)
  ?{source:config.alphaSources.packed,layout:2}
  :{source:config.alphaSources.webm,layout:1};
}
export const VIDEO_ALPHA_GLSL=`
vec4 sampleDisplayVideo(sampler2D image,vec2 uv,float videoFormat){
 uv=clamp(uv,vec2(.5/1764.0,.5/1176.0),vec2(1.0-.5/1764.0,1.0-.5/1176.0));
 if(videoFormat>1.5){
  vec3 rgb=texture2D(image,vec2(uv.x*.5,uv.y)).rgb;
  float alpha=texture2D(image,vec2(.5+uv.x*.5,uv.y)).r;
  return vec4(rgb,alpha);
 }
 vec4 rgba=texture2D(image,uv);
 return vec4(rgba.rgb,videoFormat>.5?rgba.a:1.0);
}
vec4 sampleDisplayWhite(sampler2D image,vec2 uv,float videoFormat){
 vec4 rgba=sampleDisplayVideo(image,uv,videoFormat);
 return vec4(mix(vec3(1.0),rgba.rgb,rgba.a),1.0);
}`;
