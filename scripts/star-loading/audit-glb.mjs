import fs from 'node:fs';
const file='C:/Users/CFT 02/Downloads/Hands/V2/Stage_03_Final_Export/exports/Both_Hands_V2.glb';
const b=fs.readFileSync(file),jsonSize=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+jsonSize).toString()),binStart=28+jsonSize;
function floats(index){const a=j.accessors[index],v=j.bufferViews[a.bufferView],size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[a.type];return Array.from({length:a.count},(_,i)=>Array.from({length:size},(_,c)=>b.readFloatLE(binStart+(v.byteOffset||0)+(a.byteOffset||0)+i*(v.byteStride||size*4)+c*4)));}
const animations=j.animations.map(a=>({name:a.name,rotations:a.channels.filter(c=>c.target.path==='rotation').map(c=>{const q=floats(a.samplers[c.sampler].output),first=q[0];return{bone:j.nodes[c.target.node].name,maxDelta:Math.max(...q.map(v=>2*Math.acos(Math.min(1,Math.abs(v.reduce((sum,x,i)=>sum+x*first[i],0))))))*180/Math.PI};}).filter(c=>c.maxDelta>.1)}));
const audit={file,bytes:b.length,nodes:j.nodes.length,skins:j.skins.map(s=>({name:s.name,joints:s.joints.length})),materials:j.materials.map(m=>m.name),images:j.images.length,animations};
fs.writeFileSync('qa/star-loading/source-glb-audit.json',JSON.stringify(audit,null,2));
console.log(JSON.stringify(animations.map(a=>({name:a.name,moving:a.rotations.filter(r=>/Proximal|Wrist|Palm/.test(r.bone))})),null,2));
