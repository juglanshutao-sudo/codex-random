'use strict';
const fs=require('node:fs');
const {plan}=require('./shaper.js');
try {
  const path=process.argv[2];
  if(!path) throw Error('用法：node cli.cjs examples/double-cable.json（标准输入用 -）');
  const raw=JSON.parse(fs.readFileSync(path==='-'?0:path,'utf8'));
  console.log(JSON.stringify(plan(raw),null,2));
} catch (error) { console.error(error.message); process.exitCode=1; }
