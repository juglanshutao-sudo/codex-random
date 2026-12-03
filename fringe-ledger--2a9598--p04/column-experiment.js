"use strict";
// Post-review sensitivity analysis. The registered two-method outputs are read-only.
const P=require('./phase.js');
const fs=require('node:fs'),path=require('node:path');
const out=process.argv[2] || path.join(__dirname,'evidence');
fs.mkdirSync(out,{recursive:true});
const rows=['seed,amplitude,valid,column_wrong,quality_wrong'];
const summary=[];
for(const amplitude of [0,40,80,120]) {
  let column=0,quality=0,count=0,wins=0,ties=0,losses=0;
  for(let seed=1;seed<=32;seed++){
    const r=P.run({amplitude,seed},'column'),a=r.scanScore.wrong,b=r.qualityScore.wrong;
    rows.push([seed,amplitude,r.scanScore.valid,a,b].join(','));
    column+=a;quality+=b;count+=r.scanScore.valid;wins+=a>b;ties+=a===b;losses+=a<b;
  }
  summary.push({amplitude,count,column,quality,wins,ties,losses});
}
fs.writeFileSync(path.join(out,'column-seeds.csv'),rows.join('\n')+'\n');
fs.writeFileSync(path.join(out,'column-summary.json'),JSON.stringify(summary,null,2)+'\n');
if(!process.argv[2]) fs.writeFileSync(path.join(__dirname,'column-data.js'),'globalThis.columnSummary='+JSON.stringify(summary)+';\n');
console.table(summary);
