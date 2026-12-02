// Lossless texture repack of the exported derivative, never the source GLB.
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
const root=process.cwd(),v2=process.argv.includes('--v2'),target=path.join(root,v2?'qa/star-loading-v2/exports/star-hands-v2.glb':'public/assets/star-hands.glb'),source=fs.readFileSync(target),jsonSize=source.readUInt32LE(12),j=JSON.parse(source.subarray(20,20+jsonSize)),bin=source.subarray(28+jsonSize),out=path.join(root,v2?'qa/star-loading-v2/texture-repack':'qa/star-loading/texture-repack');
fs.mkdirSync(out,{recursive:true});
const ffmpeg=path.join(root,'qa/star-loading/tools/package/ffmpeg.exe'),replacements=new Map(),report=[];
function run(args){const r=spawnSync(ffmpeg,['-hide_banner','-loglevel','error',...args],{maxBuffer:80*1024*1024});if(r.status!==0)throw Error(r.stderr.toString());return r.stdout;}
for(let i=0;i<j.images.length;i++){
 const image=j.images[i];if(image.mimeType==='image/webp')continue;
 const v=j.bufferViews[image.bufferView],png=path.join(out,`${i}.png`),webp=path.join(out,`${i}.webp`);fs.writeFileSync(png,bin.subarray(v.byteOffset,v.byteOffset+v.byteLength));
 run(['-y','-i',png,'-c:v','libwebp','-lossless','1','-compression_level','6','-pix_fmt','bgra',webp]);
 const original=run(['-i',png,'-f','rawvideo','-pix_fmt','rgba','-']),decoded=run(['-i',webp,'-f','rawvideo','-pix_fmt','rgba','-']);
 if(!original.equals(decoded))throw Error('Lossless pixel check failed: '+image.name);
 const compressed=fs.readFileSync(webp);replacements.set(image.bufferView,compressed);image.mimeType='image/webp';report.push({name:image.name,before:v.byteLength,after:compressed.length,pixelIdentical:true});
}
if(!replacements.size){console.log('Textures already optimized');process.exit(0);}
for(const animation of j.animations??[])if(animation.name==='Animation')animation.name='Star_Loading_Hands';
let offset=0;const parts=[];j.bufferViews.forEach((v,i)=>{const data=replacements.get(i)??bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength),padding=(4-data.length%4)%4;v.byteOffset=offset;v.byteLength=data.length;parts.push(data,Buffer.alloc(padding));offset+=data.length+padding;});
j.buffers[0].byteLength=offset;
j.textures.forEach(t=>{const index=t.source;if(index!==undefined&&j.images[index].mimeType==='image/webp'){t.extensions={...t.extensions,EXT_texture_webp:{source:index}};delete t.source;}});
j.extensionsUsed=[...new Set([...(j.extensionsUsed??[]),'EXT_texture_webp'])];j.extensionsRequired=[...new Set([...(j.extensionsRequired??[]),'EXT_texture_webp'])];
let json=Buffer.from(JSON.stringify(j));json=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]);const header=Buffer.alloc(20),bh=Buffer.alloc(8);header.writeUInt32LE(0x46546c67,0);header.writeUInt32LE(2,4);header.writeUInt32LE(28+json.length+offset,8);header.writeUInt32LE(json.length,12);header.writeUInt32LE(0x4e4f534a,16);bh.writeUInt32LE(offset);bh.writeUInt32LE(0x004e4942,4);
fs.writeFileSync(target,Buffer.concat([header,json,bh,...parts]));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({sourceBytes:source.length,resultBytes:fs.statSync(target).size,images:report},null,2));console.log(report,fs.statSync(target).size);
