import fs from 'node:fs';
import {createLoadingFraming,auditForearmFraming} from '../../src/loadingFraming.js';
const meta=JSON.parse(fs.readFileSync('public/assets/star-contacts.json')),b=fs.readFileSync('public/assets/star-contacts.bin'),packet={meta,data:new Float32Array(b.buffer,b.byteOffset,b.length/4)},worldHeight=2*Math.tan(7.2*Math.PI/360)*60;
const rows=[];
for(const [width,height] of [[1920,1080],[1536,864],[1440,900],[1366,768],[1280,800],[1221,893],[768,1024],[390,844],[360,740],[2560,1080]]){
 const framing=createLoadingFraming(packet,width,height,worldHeight*width/height,worldHeight),audit=auditForearmFraming(packet,framing,width,height,worldHeight);
 rows.push({width,height,fit:framing.fit,zoom:framing.zoom,downHeight:framing.down/worldHeight,worstContact:framing.worstContact,...audit});
}
fs.writeFileSync('qa/star-loading/forearm-framing-audit.json',JSON.stringify(rows,null,2));console.log(rows);
if(rows.some(r=>r.visibleEndSamples||r.contactClips))process.exitCode=1;
