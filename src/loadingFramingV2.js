// One camera-space fit for the full performance; the axle is never clamped
// independently of the routed cord to compensate for a cropped yo-yo.
const ease=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);};
// Keep every live finger contact in frame until the loop actually leaves its
// fingertip, including the deliberate final throwing-loop release.
const RELEASE=[5.84,5.12,5.30,5.48,4.94,4.75];
export function createV2LoadingFraming(packet,width,height,worldWidth,worldHeight,cameraZ=60){
 const {meta,data}=packet,portrait=1-ease(.75,1.45,width/height),pitch=Math.atan2(.075,1.1),c=Math.cos(pitch),s=Math.sin(pitch);
 const baseFit=Math.min(worldHeight/.272,worldWidth/(.36-.06*portrait)),guard=width<650?12:24;
 let best=null;
 for(let step=0;step<=55;step++){
  const zoom=.70+step*.02,fit=baseFit*zoom,offsetY=-.025*c*fit,offsetZ=-.025*s*fit;
  const all=[],caps=[];
  for(let f=0;f<meta.frames;f++){
   const base=f*meta.stride,t=f/meta.fps,points=[],bands=[[],[]];
   const p=(x,y,z,type)=>{const zz=(s*y+c*z)*fit+offsetZ;return{x:x*fit,y:(c*y-s*z)*fit+offsetY,ppw:height/worldHeight*cameraZ/(cameraZ-zz),type};};
   if(t>=.6&&t<=5.56)for(let i=0;i<meta.landmarks.count;i++){
    if(!(data[base+1]&(1<<(i%6)))||t>RELEASE[i%6])continue;
    const k=base+meta.landmarks.offset+i*3;points.push(p(data[k],data[k+1],data[k+2],'finger'));
   }
   if(t>=.6)for(let k=0;k<8;k++)points.push(p(data[base+2]+(k&1?.033:-.033),data[base+3]+(k&2?.033:-.033),data[base+4]+(k&4?.033:-.033),'body'));
   for(let h=0;h<2;h++)for(let k=0;k<8;k++){const at=base+meta.caps.offset+(h*8+k)*3;bands[h].push(p(data[at],data[at+1],data[at+2],'cap'));}
   all.push(points);caps.push(bands);
  }
  function bounds(f,x){
   let low=-worldHeight*2,high=worldHeight*2;
   for(const p of all[f]){low=Math.max(low,p.y-(height/2-24)/p.ppw);high=Math.min(high,p.y+(height/2-24)/p.ppw);}
   for(const band of caps[f]){
    const xs=band.map(p=>width/2+(p.x+x)*p.ppw);
    if(Math.max(...xs)>=-guard&&Math.min(...xs)<=width+guard)low=Math.max(low,...band.map(p=>p.y+(height/2+guard)/p.ppw));
   }
   return{low,high};
  }
  const xTrack=new Float64Array(meta.frames),downTrack=new Float64Array(meta.frames),lo=new Float64Array(meta.frames),hi=new Float64Array(meta.frames);let conflict=0;
  for(let f=0;f<meta.frames;f++){
   let left=-worldWidth,right=worldWidth;
   for(const p of all[f]){left=Math.max(left,(24-width/2)/p.ppw-p.x);right=Math.min(right,(width/2-24)/p.ppw-p.x);}
   const xs=[Math.max(left,Math.min(right,0)),left,right];
   for(const band of caps[f])xs.push(Math.min(...band.map(p=>(-width/2-guard-1)/p.ppw-p.x)),Math.max(...band.map(p=>(width/2+guard+1)/p.ppw-p.x)));
   let chosen=null;
   for(const x of xs){
    if(x<left-1e-7||x>right+1e-7)continue;
    const {low,high}=bounds(f,x),down=Math.max(low,Math.min(high,0)),bad=Math.max(0,low-high)+Math.max(0,left-right);
    const cost=bad*1e5+(x/worldWidth)**2*.4+(down/worldHeight)**2;
    if(!chosen||cost<chosen.cost)chosen={x,down,low,high,bad,cost};
   }
   if(!chosen){const x=(left+right)/2,{low,high}=bounds(f,x);chosen={x,down:low,low,high,bad:Math.max(0,low-high)+left-right};}
   xTrack[f]=chosen.x;downTrack[f]=chosen.down;lo[f]=chosen.low;hi[f]=chosen.high;conflict+=chosen.bad;
  }
  // Smooth within each frame's measured corridor. An offscreen guard protects the
  // forearm ends during interpolation between the 60 Hz authored samples.
  for(let pass=0;pass<24;pass++)for(let k=0;k<meta.frames;k++){
   const f=pass%2?meta.frames-1-k:k,l=Math.max(0,f-1),r=Math.min(meta.frames-1,f+1),x=(xTrack[l]+2*xTrack[f]+xTrack[r])/4,b=bounds(f,x);
   const horizontal=all[f].every(p=>{const sx=width/2+(p.x+x)*p.ppw;return sx>=16&&sx<=width-16;});
   if(horizontal&&b.low<=b.high){xTrack[f]=x;lo[f]=b.low;hi[f]=b.high;}
   const target=(downTrack[l]+2*downTrack[f]+downTrack[r])/4;downTrack[f]=Math.max(lo[f],Math.min(hi[f],target));
  }
  let overflow=0,clipped=0,bodyClips=0,visibleEnds=0,worstContact=null,travel=0;
  for(let f=0;f<meta.frames;f++){
   for(const p of all[f]){
    const sx=width/2+(p.x+xTrack[f])*p.ppw,sy=height/2-(p.y-downTrack[f])*p.ppw,excess=Math.max(0,12-sx,sx-width+12,12-sy,sy-height+12);
    if(excess>0){clipped++;if(p.type==='body')bodyClips++;if(excess>overflow){overflow=excess;worstContact={time:f/meta.fps,type:p.type,x:sx,y:sy};}}
   }
   for(const band of caps[f]){
    const xs=band.map(p=>width/2+(p.x+xTrack[f])*p.ppw),ys=band.map(p=>height/2-(p.y-downTrack[f])*p.ppw);
    if(Math.max(...xs)>=0&&Math.min(...xs)<=width&&Math.max(...ys)>=0&&Math.min(...ys)<=height)visibleEnds++;
   }
   if(f)travel+=Math.hypot(xTrack[f]-xTrack[f-1],downTrack[f]-downTrack[f-1]);
  }
  const cost=conflict*1e5+overflow*100+clipped*10+visibleEnds*1e4+Math.abs(zoom-1)+travel/worldHeight*.12;
  if(!best||cost<best.cost)best={fit,zoom,down:Math.max(...downTrack),downTrack,xTrack,portrait,pitch,offsetX:xTrack[0],offsetY,offsetZ,guard,clipped,overflow,bodyClips,visibleEnds,worstContact,cost,fullTrajectory:true};
 }
 return best;
}
