import fs from 'node:fs';
import {createLoadingFraming,auditForearmFraming} from '../../src/loadingFraming.js';
const root=process.cwd(),folder=root+'/qa/star-loading-v2';
const rows=fs.readdirSync(folder+'/contact-bake').filter(f=>f.endsWith('.json')).sort().flatMap(f=>JSON.parse(fs.readFileSync(folder+'/contact-bake/'+f)));
const caps=JSON.parse(fs.readFileSync(folder+'/forearm-caps.json')),contacts=['P','B','E','C','A','D'].map(id=>({id})),stride=8+48+36;
const meta={choreographyVersion:2,fps:60,frames:367,stride,contacts,caps:{offset:8},landmarks:{offset:56,count:12}},data=new Float32Array(367*stride),convert=p=>[p[0],p[2],-p[1]];
rows.forEach((r,i)=>{const b=i*stride;let owned=0;contacts.forEach((c,k)=>{if(r.sections[c.id]&&!r.free.includes(c.id))owned|=1<<k;});data.set([owned,owned,...convert(r.axle),r.spin,r.visibleLength,r.woundReserve],b);data.set(caps.frames[i].flatMap(convert),b+8);contacts.forEach((c,k)=>{const p=r.sections[c.id];data.set(p?convert(p[c.id==='P'?20:12]):[0,0,0],b+56+k*3);});data.set(caps.tips[i].flatMap(convert),b+74);});
const report=[];
for(const [width,height] of [[1920,1080],[1536,864],[1440,900],[1366,768],[1280,800],[390,844]]){
 const h=2*Math.tan(7.2*Math.PI/360)*60,w=h*width/height,f=createLoadingFraming({meta,data},width,height,w,h),audit=auditForearmFraming({meta,data},f,width,height,h);
 const row={width,height,zoom:f.zoom,overflow:f.overflow,bodyClips:f.bodyClips,...audit,worstContent:f.worstContact};report.push(row);console.log(row);
 if(width===1920)fs.writeFileSync(folder+'/framing-1920.json',JSON.stringify({fps:60,fit:f.fit,pitch:f.pitch,offsetY:f.offsetY,offsetZ:f.offsetZ,xTrack:Array.from(f.xTrack),downTrack:Array.from(f.downTrack)}));
}
fs.writeFileSync(folder+'/framing-audit.json',JSON.stringify(report,null,2));
