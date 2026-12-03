'use strict';
const fs=require('node:fs'), g=require('./geometry.js'),paper=require('./print.js');
if(process.argv.length<3||process.argv.length>4){
  console.error('Usage: node cli.js pattern.json [drawing.svg]');process.exit(2);
}
try {
  const p=JSON.parse(fs.readFileSync(process.argv[2],'utf8')), r=g.analyze(p);
  if(process.argv[3])fs.writeFileSync(process.argv[3],paper.sheet(p,r));
  console.log(JSON.stringify({name:p.name,units:p.units,totalEase:r.total,outOfRange:r.outside,sections:r.rows},null,2));
} catch(error){console.error(error.message);process.exitCode=1;}
