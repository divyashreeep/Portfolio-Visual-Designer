import {createV2LoadingFraming} from './loadingFramingV2.js';
// Fit the complete authored performance, not just its final pose. Measurements
// enclose the actual last 4 mm of each forearm, evaluated from the saved rig.
const ease=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);};
const RELEASE_STARTS=[5.64,5.02,5.20,5.38,4.84,4.65];
export function createLoadingFraming(packet,width,height,worldWidth,worldHeight,cameraZ=60){
 if(packet.meta.choreographyVersion===2)return createV2LoadingFraming(packet,width,height,worldWidth,worldHeight,cameraZ);
 const {meta,data}=packet,portrait=1-ease(.75,1.45,width/height),pitch=Math.atan2(.075,1.1),c=Math.cos(pitch),s=Math.sin(pitch);
 const baseFit=Math.min(worldHeight/.272,worldWidth/(.36-.06*portrait)),guard=Math.max(16,Math.min(24,height*.02));
 let best=null;
 for(let step=0;step<=80;step++){
  const zoom=1+step*.01,fit=baseFit*zoom,offsetY=-.025*c*fit-worldHeight*portrait*.29,offsetZ=-.025*s*fit;
  let lower=-Infinity,upper=Infinity;
  for(let frame=42;frame<=333;frame++)for(let i=0;i<meta.landmarks.count;i++){
   const base=frame*meta.stride;if(!(data[base+1]&(1<<(i%6)))||frame/meta.fps>RELEASE_STARTS[i%6])continue;
   const p=base+meta.landmarks.offset+i*3,x=data[p]*fit,z=(s*data[p+1]+c*data[p+2])*fit+offsetZ,ppw=height/worldHeight*cameraZ/(cameraZ-z);
   lower=Math.max(lower,(12-width/2)/ppw-x);upper=Math.min(upper,(width/2-12)/ppw-x);
  }
  const preferred=-.015*fit*portrait,offsetX=lower<=upper?Math.max(lower,Math.min(upper,preferred)):preferred;
  const requiredDown=new Float64Array(meta.frames);
  for(let frame=0;frame<meta.frames;frame++){
   const base=frame*meta.stride,withdraw=worldHeight*portrait*.25*ease(5.56,6.1,frame/meta.fps);
   for(let hand=0;hand<2;hand++){
    let left=Infinity,right=-Infinity,required=0;
    for(let k=0;k<8;k++){
     const p=base+meta.caps.offset+(hand*8+k)*3,x=data[p]*fit+offsetX,y=(c*data[p+1]-s*data[p+2])*fit+offsetY-withdraw,z=(s*data[p+1]+c*data[p+2])*fit+offsetZ;
     const ppw=height/worldHeight*cameraZ/(cameraZ-z),sx=width/2+x*ppw;
     left=Math.min(left,sx);right=Math.max(right,sx);required=Math.max(required,y+(height/2+guard)/ppw);
    }
    if(right>=-guard&&left<=width+guard)requiredDown[frame]=Math.max(requiredDown[frame],required);
   }
  }
  for(let frame=42;frame<=333;frame++)for(let i=0;i<meta.landmarks.count;i++){
   const base=frame*meta.stride;if(!(data[base+1]&(1<<(i%6)))||frame/meta.fps>RELEASE_STARTS[i%6])continue;
   const p=base+meta.landmarks.offset+i*3,y=(c*data[p+1]-s*data[p+2])*fit+offsetY-worldHeight*portrait*.25*ease(5.56,6.1,frame/meta.fps),z=(s*data[p+1]+c*data[p+2])*fit+offsetZ,ppw=height/worldHeight*cameraZ/(cameraZ-z);
   requiredDown[frame]=Math.max(requiredDown[frame],y-(height/2-16)/ppw);
  }
  // Anticipate the clearance requirement and ease out of it. Averaging this
  // dilated envelope remains >= the original requirement at every sample.
  const radius=12,dilated=new Float64Array(meta.frames),downTrack=new Float64Array(meta.frames);
  for(let i=0;i<meta.frames;i++)for(let j=Math.max(0,i-radius);j<=Math.min(meta.frames-1,i+radius);j++)dilated[i]=Math.max(dilated[i],requiredDown[j]);
  for(let i=0;i<meta.frames;i++){let sum=0,weight=0;for(let j=Math.max(0,i-radius);j<=Math.min(meta.frames-1,i+radius);j++){const w=Math.exp(-(((j-i)/6)**2)/2);sum+=dilated[j]*w;weight+=w;}downTrack[i]=sum/weight;}
  const down=Math.max(...downTrack);let overflow=0,clipped=0,worstContact=null;
  for(let frame=42;frame<=Math.min(meta.frames-1,333);frame++){
   const base=frame*meta.stride,mask=data[base+1],withdraw=worldHeight*portrait*.25*ease(5.56,6.1,frame/meta.fps);
   for(let i=0;i<meta.landmarks.count;i++)if(mask&(1<<(i%6))){
    if(frame/meta.fps>RELEASE_STARTS[i%6])continue;
    const p=base+meta.landmarks.offset+i*3,x=data[p]*fit+offsetX,y=(c*data[p+1]-s*data[p+2])*fit+offsetY-downTrack[frame]-withdraw,z=(s*data[p+1]+c*data[p+2])*fit+offsetZ;
    const ppw=height/worldHeight*cameraZ/(cameraZ-z),sx=width/2+x*ppw,sy=height/2-y*ppw;
    const excess=Math.max(0,12-sx,sx-width+12,12-sy,sy-height+12);
    if(excess>0){clipped++;if(excess>overflow){overflow=excess;worstContact={time:frame/meta.fps,contact:meta.contacts[i%6].id,x:sx,y:sy};}}
   }
  }
  const cost=(zoom-1)*.7+down/worldHeight*1.5+overflow*10+clipped;
  if(!best||cost<best.cost)best={fit,zoom,down,downTrack,portrait,pitch,offsetX,offsetY,offsetZ,guard,clipped,overflow,worstContact,cost};
 }
 return best;
}

export function auditForearmFraming(packet,framing,width,height,worldHeight,cameraZ=60){
 const {meta,data}=packet,{fit,down,pitch,offsetX,offsetY,offsetZ,portrait}=framing,c=Math.cos(pitch),s=Math.sin(pitch);let visible=0,worst=null;
 for(let frame=0;frame<meta.frames;frame++)for(let hand=0;hand<2;hand++){
  let left=Infinity,right=-Infinity,top=Infinity,bottom=-Infinity;
  for(let k=0;k<8;k++){
   const p=frame*meta.stride+meta.caps.offset+(hand*8+k)*3,x=data[p]*fit+(framing.xTrack?.[frame]??offsetX),y=(c*data[p+1]-s*data[p+2])*fit+offsetY-framing.downTrack[frame]-(framing.fullTrajectory?0:worldHeight*portrait*.25*ease(5.56,6.1,frame/meta.fps)),z=(s*data[p+1]+c*data[p+2])*fit+offsetZ;
   const ppw=height/worldHeight*cameraZ/(cameraZ-z),sx=width/2+x*ppw,sy=height/2-y*ppw;left=Math.min(left,sx);right=Math.max(right,sx);top=Math.min(top,sy);bottom=Math.max(bottom,sy);
  }
  if(right>=0&&left<=width&&bottom>=0&&top<=height){visible++;worst={frame,hand,bounds:[left,top,right,bottom]};}
 }
 return{samples:meta.frames*2,visibleEndSamples:visible,worst,contactClips:framing.clipped,maxContactOverflow:framing.overflow};
}


