// Play using only the displayed evidence; emit an importable campaign record.
"use strict";
const fs=require("node:fs");
const path=require("node:path");
const U=require("../engine.js");
const s=U.start("WITNESS-32");
for(let round=0;round<3;round++){
  let b;
  for(let j=0;j<12;j++){
    U.apply(s,{kind:"scan",arg:j%2});
    const unresolved=s.scans.findIndex(obs=>!obs.hit&&obs.assay===null);
    if(j===3&&unresolved!==-1)U.apply(s,{kind:"assay",arg:unresolved});
    b=U.belief(round,U.masks(s.scans));
    if(Math.max(...b)>.85)break;
  }
  U.apply(s,{kind:"file",arg:b.indexOf(Math.max(...b))});
  if(round<2)U.apply(s,{kind:"advance",arg:0});
}
fs.writeFileSync(path.join(__dirname,"campaign.json"),JSON.stringify(U.record(s),null,2)+"\n");
console.log(JSON.stringify(s.results,null,2));
