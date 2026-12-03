#!/usr/bin/env node
const fs=require('node:fs');
const Q=require('./core.js');
if(process.argv.length!==3){console.error('用法：node render.cjs 稿件.quill.json > 作品.svg');process.exitCode=2;}
else {
  try {
    const input=fs.readFileSync(process.argv[2],'utf8');
    process.stdout.write(Q.svg(Q.compile(JSON.parse(input))));
  } catch(err){console.error(err.message);process.exitCode=1;}
}
