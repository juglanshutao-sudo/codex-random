const assert = require('node:assert/strict');
const P = require('../core.js');
const demo = require('../sample.js');
const p = P.propose(demo).project;
assert.equal(P.propose(p).moves.length,0);
assert.deepEqual(P.inspect(p),{issues:[],pending:[]});
assert.throws(()=>P.handoff(demo),/pending/);
const invalid = P.clone(p);
invalid.entries[1].id = invalid.entries[0].id;
assert.throws(()=>P.validate(invalid),/Duplicate/);
const changed=P.clone(p);
changed.entries[0].label='=3+7';
changed.entries[1].location='A, "B"\nC';
const csv=P.csv(changed);
assert.match(csv,/"'=3\+7"/);
assert.match(csv,/"A, ""B""\nC"/);
assert.ok(csv.startsWith('\uFEFF'));
const random = seed => () => (seed = (1664525*seed+1013904223) >>> 0);
const pick = random(11071);
let plans=0;
for(let n=0;n<400;n++){
  const test = {version:1,name:'Test',universes:3,entries:[]};
  for(let i=0;i<20;i++){
    const size=1+pick()%32;
    const fixed=pick()%5===0;
    const start=fixed || pick()%3 ? 1+pick()%(513-size) : null;
    test.entries.push({id:'L'+i,kind:'fixture',label:'mode',location:'bar',size,fixed,start,universe:1+pick()%3});
  }
  const before=JSON.stringify(test);
  let r;
  try { r=P.propose(test); }
  catch(e) {assert.match(e.message,/Fixed overlap|no plan/);}
  if(r){
    assert.deepEqual(P.inspect(r.project),{issues:[],pending:[]});
    assert.deepEqual(P.propose(r.project).moves,[]);
    for(const [i,e] of test.entries.entries()) if(e.fixed) assert.deepEqual(e,r.project.entries[i]);
    plans++;
  }
  assert.equal(before,JSON.stringify(test));
}
assert.ok(plans>0 && plans<400);
console.log('PASS deterministic replay, CSV quoting/formula handling, export gating, duplicate ID rejection');
console.log('PASS 400 seeded three-universe projects; '+plans+' complete atomic plans, '+(400-plans)+' blocked');
