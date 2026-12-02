const assert=require('node:assert/strict'),root=process.argv[2];
const E=require(root+'/engine.js'), levels=require(root+'/levels.js'), refs=require(root+'/evidence/core-probe.json');
for(const [i,l] of levels.entries()){
 const sol=Array(l.w*l.h); for(const [zone,arr] of Object.entries(refs[i].solution)) for(const c of arr) sol[c]=+zone;
 let checked=0,good=0,dead=0;
 for(const [cell,truth] of sol.entries()) {
  if(l.wells.includes(cell)) continue;
  for(let chosen=0;chosen<l.wells.length;chosen++){
   const b=E.blank(l); b[cell]=chosen;
   const actual=E.complete(l,b); assert.equal(!!actual,chosen===truth);if(actual){assert(E.examine(l,actual).won);good++;}else dead++;checked++;
  }
 }
 console.log(i+1,checked,good,dead);
}
