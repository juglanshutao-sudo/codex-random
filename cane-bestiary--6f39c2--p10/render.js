#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const engine=require('./engine.js');
function run(args) {
  if(args.length===1 && args[0]==='--help') {console.log('node render.js RECIPE.json plate|lineage OUTPUT.svg');return;}
  if(args.length!==3 || !['plate','lineage'].includes(args[1])) throw Error('用法：node render.js RECIPE.json plate|lineage OUTPUT.svg');
  if(!args[2].toLowerCase().endsWith('.svg')) throw Error('输出文件名需要 .svg');
  const raw=fs.readFileSync(args[0]); if(raw.length>524288) throw Error('配方上限 512 KiB');
  const svg=engine[args[1]](JSON.parse(raw));
  fs.writeFileSync(args[2],svg);
}
try{run(process.argv.slice(2));}catch(error){console.error(error.message);process.exitCode=1;}
