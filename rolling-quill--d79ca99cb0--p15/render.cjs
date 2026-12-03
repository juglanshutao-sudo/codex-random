#!/usr/bin/env node
const fs=require('node:fs');
const Q=require('./core.js');
const Press=require('./press.js');
const [input,...flags]=process.argv.slice(2);
const format=flags.join(' ');
if(!input||!['','--plates','--plates --marks'].includes(format)){
  console.error('用法：node render.cjs 稿件.json > 作品.svg\n套印：node render.cjs 稿件.json --plates [--marks] > 分版.zip');
  process.exitCode=2;
}else {
  try {
    const model=Q.compile(JSON.parse(fs.readFileSync(input,'utf8')));
    if(!flags.length)process.stdout.write(Q.svg(model));
    else process.stdout.write(Press.zip(Press.archiveFiles(model,Q.layout(model),flags.includes('--marks')||model.doc.registrationMarks===true)));
  } catch(err){console.error(err.message);process.exitCode=1;}
}
