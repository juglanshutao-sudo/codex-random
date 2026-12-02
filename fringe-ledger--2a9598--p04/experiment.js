"use strict";
const {run}=require('./phase.js');
const fs=require('node:fs');
const path=require('node:path');
const target=process.argv[2] || path.join(__dirname,'evidence');
fs.mkdirSync(target,{recursive:true});
const rows=['seed,amplitude,valid,row_wrong,quality_wrong,residue_cells'];
const summary=[];
for (const amplitude of [0,40,80,120]) {
  let wins=0, losses=0, ties=0, rowErrors=0, qualityErrors=0, count=0;
  for (let seed=1;seed<=32;seed++) {
    const r=run({seed,amplitude});
    const a=r.scanScore.wrong,b=r.qualityScore.wrong,n=r.scanScore.valid;
    rows.push([seed,amplitude,n,a,b,r.charges.length].join(','));
    wins+=b<a; losses+=b>a; ties+=b===a;
    rowErrors+=a; qualityErrors+=b; count+=n;
  }
  summary.push({amplitude,wins,ties,losses,rowErrors,qualityErrors,count,
    rowRate:rowErrors/count,qualityRate:qualityErrors/count,pairedDifference:(rowErrors-qualityErrors)/count});
}
fs.writeFileSync(path.join(target,'seeds.csv'),rows.join('\n')+'\n');
fs.writeFileSync(path.join(target,'summary.json'),JSON.stringify(summary,null,2)+'\n');
console.table(summary);
if (!process.argv[2]) fs.writeFileSync(path.join(__dirname,'summary-data.js'),
  'globalThis.pairedSummary = '+JSON.stringify(summary)+';\n');
