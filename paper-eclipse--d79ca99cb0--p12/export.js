#!/usr/bin/env node
'use strict';
const fs=require('node:fs'), path=require('node:path'), E=require('./engine');
function main(){
  const [scoreFile,output]=process.argv.slice(2);
  if(!scoreFile||!output||process.argv.length!==4) throw Error('Usage: node export.js SCORE.json OUTPUT_DIRECTORY');
  if(fs.statSync(scoreFile).size>2e6)throw Error('Score exceeds 2 MB');
  const score=E.validate(JSON.parse(fs.readFileSync(scoreFile,'utf8')));
  const n=score.frames.length;
  const trace={title:score.title,frames:n,fps:score.fps,cell_size_mm:E.size(n),centre_mm:[105,139],
    image_radius_mm:E.R,slot_mid_radius_mm:79,slot_width_mm:1.5,slot_length_mm:10,
    samples:Array.from({length:2*n+1},(_,i)=>({phase:i/2,...E.sample(n,i/2)}))};
  fs.mkdirSync(output,{recursive:true});
  for(const [name,content] of [['disc.svg',E.sheet(score)],['mirror.svg',E.proof(score)],['sampling.json',JSON.stringify(trace,null,2)]]){
    fs.writeFileSync(path.join(output,name),content+'\n');
  }
  console.log(score.title+' · '+n+' cells · '+score.fps+' fps · A4 210 × 297 mm');
}
try{main()}catch(err){console.error('paper-eclipse: '+err.message);process.exitCode=1}
