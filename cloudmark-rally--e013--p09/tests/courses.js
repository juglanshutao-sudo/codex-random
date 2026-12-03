"use strict";
const assert=require("node:assert/strict");
const G=require("../game.js");
// Each frontier uses dominance only within the same beat, position and stamp count.
function solve(c,allowClimb=true) {
  let frontier=[{s:G.initial(c),path:[]}];
  for(let t=0;t<G.LIMIT;t++) {
    const next=new Map(),field=G.thermals(c,t);
    for(const {s,path} of frontier) for(let a=0;a<(allowClimb?7:6);a++) {
      const n=G.action(c,s,a,field);
      if(!n)continue;
      if(n.outcome==="finished")return [...path,a];
      if(n.outcome!=="flying")continue;
      const key=n.cell*3+n.mark;
      if(!next.has(key)||next.get(key).s.alt<n.alt)next.set(key,{s:n,path:[...path,a]});
    }
    frontier=[...next.values()];
  }
  return null;
}
const reports=[];
for(let seed=1;seed<=96;seed++) {
  const c=G.course(seed), route=solve(c);
  assert.ok(route,"unwinnable seed "+seed);
  assert.equal(solve(c,false),null,"thermal unnecessary seed "+seed);
  assert.equal(G.replay(c,route).at(-1).outcome,"finished");
  reports.push({seed,turns:route.length,circles:route.filter(a=>a===6).length,route});
}
console.log(JSON.stringify(reports,null,1));
