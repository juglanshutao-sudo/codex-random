'use strict';
const fs=require('node:fs');
const R=require('./engine'),levels=require('./levels').map(R.diagram);
try {
  const filename=process.argv[2];
  if(!filename) throw Error('用法：node verify.js <证书.json>');
  const c=JSON.parse(fs.readFileSync(filename,'utf8'));
  const l=levels.find(l=>l.id===c.plate);
  if(!l) throw Error('未知题号');
  R.verify(l,c);
  console.log(l.name+' / '+c.steps.length+' 步 / 局部证书有效 / '+(c.restored?'轮廓已复原':'尚在修复中'));
} catch(e){console.error(e.message);process.exitCode=1}
