import fs from 'node:fs';
const folder='qa/string-contact-v5',before=JSON.parse(fs.readFileSync(`${folder}/before/render-curve.json`)),after=JSON.parse(fs.readFileSync('qa/star-loading-v2/render-curve.json'));
const distance=(a,b)=>Math.hypot(...a.map((v,k)=>v-b[k]));
function turns(row){
 const angles=[];
 for(let i=1;i<row.points.length-1;i++){
  const a=row.points[i].map((v,k)=>v-row.points[i-1][k]),b=row.points[i+1].map((v,k)=>v-row.points[i][k]),x=Math.hypot(...a),y=Math.hypot(...b);
  // Ignore an angular diagnostic for edges below 80 microns; its tangent is
  // ill-conditioned and smaller than one tenth of the cord diameter.
  if(Math.min(x,y)<.00008)continue;
  angles.push(Math.acos(Math.max(-1,Math.min(1,a.reduce((s,v,k)=>s+v*b[k],0)/x/y)))*180/Math.PI);
 }
 angles.sort((a,b)=>a-b);return {maximum:angles.at(-1)??0,p95:angles[Math.floor(angles.length*.95)]??0,over45:angles.filter(x=>x>45).length};
}
const frames=after.map((r,f)=>({frame:f,time:r.time,before:turns(before[f]),after:turns(r),maxMovement:Math.max(...r.points.map((p,k)=>distance(p,before[f].points[k]))),axleError:distance(r.points.at(-1),before[f].points.at(-1)),ownersUnchanged:JSON.stringify(r.owners)===JSON.stringify(before[f].owners)}));
const report={frames:frames.length,largeTurnsBefore:frames.reduce((n,r)=>n+r.before.over45,0),largeTurnsAfter:frames.reduce((n,r)=>n+r.after.over45,0),maxMovement:Math.max(...frames.map(r=>r.maxMovement)),axleError:Math.max(...frames.map(r=>r.axleError)),ownershipPreserved:frames.every(r=>r.ownersUnchanged),arrivalCurvePreserved:frames.at(-1).maxMovement===0,rows:frames};
fs.writeFileSync(`${folder}/curvature-comparison.json`,JSON.stringify(report,null,2));console.log(JSON.stringify({...report,rows:undefined}));
