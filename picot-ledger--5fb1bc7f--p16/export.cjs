'use strict';
const fs=require('node:fs');
const {compile,witness}=require('./engine');
const {sheet}=require('./drawing');
if(process.argv.length!==4) {
  console.error('用法：node export.cjs 输入.picot 输出.svg');
  process.exit(2);
}
try {
  const m=compile(fs.readFileSync(process.argv[2],'utf8'));
  if(m.errors.length)throw Error(m.errors.map(witness).join('\n'));
  fs.writeFileSync(process.argv[3],sheet(m));
  console.log(m.title+' · '+m.ds+' DS · '+m.joins.length+' 处合法接点 → '+process.argv[3]);
}catch(err){console.error(err.message);process.exitCode=1;}
