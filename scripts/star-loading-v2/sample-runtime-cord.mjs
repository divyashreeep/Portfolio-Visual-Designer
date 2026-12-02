import fs from 'node:fs';
import {AnimationMixer,Vector3,Quaternion,Euler,Matrix4} from 'three';
import {load} from './gltf-skeleton.mjs';
import {createLoadingFraming} from '../../src/loadingFraming.js';
const folder='qa/star-loading-v2',root=folder+'/exports',model=load(root+'/star-hands-v2.glb'),mixer=new AnimationMixer(model.root);
model.clips.forEach(clip=>mixer.clipAction(clip).play());
const meta=JSON.parse(fs.readFileSync(root+'/star-contacts.json')),buffer=fs.readFileSync(root+'/star-contacts.bin'),data=new Float32Array(buffer.buffer,buffer.byteOffset,buffer.length/4),a=new Vector3(),b=new Vector3(),out=[];
const bones=meta.contacts.map(c=>model.root.getObjectByName(c.bone));
const COUNT=meta.renderSamples??640;
const curveBytes=meta.renderCurve?fs.readFileSync(root+'/'+meta.renderCurve.file):null,curve=curveBytes?new Float32Array(curveBytes.buffer,curveBytes.byteOffset,curveBytes.byteLength/4):null,tags=curve?new Uint32Array(curve.buffer,curve.byteOffset,curve.length):null;
const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u);};
const [width,height]=(process.argv.find(a=>a.startsWith('--viewport='))?.split('=')[1]??'1920x1080').split('x').map(Number),H=2*Math.tan(7.2*Math.PI/360)*60,W=H*width/height;
const framing=createLoadingFraming({meta,data},width,height,W,H),orientation=new Quaternion().setFromEuler(new Euler(.03,Math.PI+.45,.03));
const wrapper=new Matrix4(),inverse=new Matrix4(),position=new Vector3(),unitScale=new Vector3().setScalar(framing.fit),pitch=new Quaternion().setFromEuler(new Euler(framing.pitch,0,0));
function resample(points,count){let length=0,k=1;const ds=[0];for(let i=1;i<points.length;i++){length+=points[i].distanceTo(points[i-1]);ds.push(length);}return Array.from({length:count+1},(_,i)=>{const d=length*i/count;while(k<points.length-1&&ds[k]<d)k++;return points[k-1].clone().lerp(points[k],(d-ds[k-1])/(ds[k]-ds[k-1]||1));});}
for(let frame=0;frame<meta.frames;frame++){
 const t=Math.min(meta.duration,(frame+(process.argv.includes('--native')?0:.5))/meta.fps),poseTime=frame/meta.fps,base=frame*meta.stride,points=[];mixer.setTime(Math.min(meta.duration-1e-6,poseTime));model.root.updateMatrixWorld(true);let offset=8;
 meta.contacts.forEach((c,i)=>{
  const bit=1<<i;if(data[base]&bit)for(let k=0;k<c.count;k++){
   a.fromArray(data,base+offset+k*3);if(data[base+1]&bit)a.applyMatrix4(bones[i].matrixWorld);points.push(a.clone());
  }offset+=c.count*3;
 });
 a.fromArray(data,base+2);points.push(a.clone());
 const convert=p=>[p.x,-p.z,p.y],rendered=curve?Array.from({length:COUNT+1},(_,i)=>{
  const at=(frame*(COUNT+1)+i)*4,p=new Vector3().fromArray(curve,at),tag=tags[at+3],owner=meta.renderCurve.packedNormals?(tag&255)-1:curve[at+3];if(owner>=0)p.applyMatrix4(bones[owner].matrixWorld);
  const extra=Math.max(0,H/height*.8/framing.fit-.00042);
  if(meta.renderCurve.packedNormals&&extra){const n=new Vector3(((tag>>>8&255)-128)/127,((tag>>>16&255)-128)/127,((tag>>>24&255)-128)/127),weight=n.length();if(owner>=0&&weight)n.transformDirection(bones[owner].matrixWorld).multiplyScalar(weight);p.addScaledVector(n,extra);}
  return p;
 }):resample(points,COUNT);
 // Mirror the two post-routing render operations, not only the baked route.
 position.set(framing.xTrack[frame],framing.offsetY-framing.downTrack[frame],framing.offsetZ);
 wrapper.compose(position,pitch,unitScale);inverse.copy(wrapper).invert();
 rendered.forEach(p=>p.applyMatrix4(wrapper));
 const axle=rendered.at(-1).clone(),slack=.055*framing.fit*smooth(5.90,6.1,t);
 for(let i=1;i<COUNT;i++)rendered[i].y-=slack*Math.sin(Math.PI*i/COUNT);
 const start=axle.clone().sub(new Vector3(.0039,.0003,0).multiplyScalar(framing.fit).applyQuaternion(orientation)),normal=new Vector3(0,0,1).applyQuaternion(orientation),rim=.06*framing.fit*.60;
 for(let i=0;i<COUNT;i++){const relative=rendered[i].clone().sub(start),near=smooth(1.8*rim,rim,relative.length()),tail=Math.max(0,Math.min(1,(i/COUNT-.72)/.28));rendered[i].addScaledVector(normal,-relative.dot(normal)*near*near*tail*tail*smooth(5.84,6.1,t));}
 rendered.forEach(p=>p.applyMatrix4(inverse));
 out.push({time:t,poseTime,frame,radius:Math.max(H/height*.8,.00042*framing.fit)/framing.fit,points:rendered.map(convert),raw:points.map(convert),high:rendered.map(convert)});
}
fs.writeFileSync(process.argv.find(a=>a.startsWith('--out='))?.slice(6)??folder+'/runtime-midpoint-cord.json',JSON.stringify(out));console.log('Sampled',out.length,'Three.js render states at half-frame requests; skeletal and cord samples share the authored 60 Hz state');
