// Deterministic paired comparison. Equal stopping threshold, budget and tie policy.
"use strict";
const U=require("../engine.js");
function run(seed,plan) {
  const s=U.start(seed);
  for(let r=0;r<3;r++){
    for(let j=0;j<12;j++){
      const masks=U.masks(s.scans), f=U.forecast(r,masks);
      const lens=plan==="alternating" ? j%2 : (f[1].gain>f[0].gain ? 1:0);
      U.apply(s,{kind:"scan",arg:lens});
      if(j===3){
        const pos=s.scans.findIndex(x=>!x.hit&&x.assay===null);
        if(pos>=0&&s.credits)U.apply(s,{kind:"assay",arg:pos});
      }
      const b=U.belief(r,U.masks(s.scans));
      if(Math.max(...b)>=.85||j===11){U.apply(s,{kind:"file",arg:b.indexOf(Math.max(...b))});break;}
    }
    if(r<2)U.apply(s,{kind:"advance",arg:0});
  }
  return s.results;
}
for(const plan of ["alternating","information gain"]){
  const stats={policy:plan,campaigns:96,correct:0,specimens:288,points:0,draws:0};
  for(let i=0;i<stats.campaigns;i++)for(const r of run("POLICY-"+i,plan)){
    stats.correct+=Number(r.right);stats.points+=r.points;stats.draws+=r.draws;
  }
  console.log(JSON.stringify(stats));
}
