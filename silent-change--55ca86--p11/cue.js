#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {plots,search,replay}=require('./engine');
const [op,id,file]=process.argv.slice(2);
const p=plots.find(x=>x.id===id);
try{
  if(!p || !['solve','check'].includes(op) || (op==='check' && !file)){
    throw Error('用法: node cue.js solve <half-turn|crossing|lights-up> 或 node cue.js check <关卡> <解谱.json>');
  }
  const result=op==='solve'?search(p):replay(p,JSON.parse(fs.readFileSync(file,'utf8')));
  console.log(JSON.stringify(result,null,2));
  if(op==='check'&&!result.win)process.exitCode=1;
}catch(e){console.error(e.message);process.exitCode=2;}
