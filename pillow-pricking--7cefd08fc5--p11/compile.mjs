import fs from 'node:fs';
import {compile,pricking} from './lace.mjs';
const [src,svg]=process.argv.slice(2);
if(!src){console.error('Usage: node compile.mjs PATTERN.json [PRINT.svg]');process.exitCode=2;}
else try{
  const pattern=JSON.parse(fs.readFileSync(src,'utf8')), m=compile(pattern);
  const instructions=m.steps.map((s,i)=>({step:s.n,site:s.id,pin:[pattern.sites[i].x,pattern.sites[i].y],pinSide:pattern.sites[i].pin,moves:pattern.sites[i].stitch,inputs:s.inputs,incoming:s.before,outputs:[s.after.slice(0,2),s.after.slice(2)]}));
  const traces=Object.fromEntries([...m.paths].map(([id,p])=>[id,{hang:p.start,visits:m.steps.filter(s=>s.after.includes(id)).map(s=>({step:s.n,outlet:s.id+(s.after.indexOf(id)<2?'.L':'.R'),partner:s.after[s.after.indexOf(id)^1]})),exit:p.out}]));
  if(svg)fs.writeFileSync(svg,pricking(pattern));
  console.log(JSON.stringify({name:pattern.name,instructions,traces},null,2));
}catch(e){console.error(e.message);process.exitCode=1;}
