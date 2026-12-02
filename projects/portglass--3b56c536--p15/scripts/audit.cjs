"use strict";
const assert = require("node:assert/strict");
const O = require("../optics");
const plates = require("../levels");

// This oracle explicitly compares candidates against every possible exit. It uses
// no count map, no production sorting callback and no knowledge of an answer.
function directPartition(survivors) {
  const size=survivors[0].sig.length;
  const ranking=[];
  for (let p=0;p<size;p++) {
    const buckets=[];
    for(let exit=0;exit<size;exit++) {
      const count=survivors.filter(c=>c.sig[p]===exit).length;
      if(count) buckets.push([exit,count]);
    }
    if(buckets.length>1) ranking.push({port:p,worst:Math.max(...buckets.map(b=>b[1])),buckets});
  }
  const ordered=[];
  while(ranking.length) {
    let best=0;
    for(let i=1;i<ranking.length;i++) if(ranking[i].worst<ranking[best].worst)best=i;
    ordered.push(...ranking.splice(best,1));
  }
  return ordered;
}

function audit(spec){
  const model=O.compile(spec);
  const visited=new Map();
  const ids=model.candidates;
  function check(subset) {
    const key=subset.map(c=>c.layout).join(",");
    if(visited.has(key))return visited.get(key);
    const expected=directPartition(subset);
    assert.deepEqual(O.rankings(subset),expected);
    visited.set(key,expected);
    return expected;
  }
  const trials=[];
  for(const truth of ids){
    for(let p=0;p<truth.sig.length;p++) {
      assert.equal(truth.sig[truth.sig[p]],p);
      const state={model:{...model,target:truth.sig},survivors:ids,log:[]};
      O.probe(state,p);assert(state.survivors.includes(truth));check(state.survivors);
      const count=state.survivors.length;
      assert(O.probe(state,truth.sig[p]).repeated);assert.equal(state.log.length,1);assert.equal(state.survivors.length,count);
    }
    const run=baseline=>{
      const state={model:{...model,target:truth.sig},survivors:ids,log:[]};
      let ranked;
      while((ranked=check(state.survivors)).length) {
        const best=baseline ? ranked.reduce((a,b)=>a.port<b.port?a:b) : ranked[0];
        const before=state.survivors.length;
        O.probe(state,best.port);
        assert(state.survivors.includes(truth));assert(state.survivors.length<before);
      }
      const expected=ids.filter(c=>String(c.sig)===String(truth.sig));
      assert.deepEqual(state.survivors,expected);
      return state.log.map(p=>[p.port+1,p.exit+1,p.count]);
    };
    trials.push({layout:truth.layout,signature:truth.sig,minimax:run(false),firstInformative:run(true)});
  }
  return {name:spec.name,rows:spec.rows,states:visited.size,trials};
}
assert.deepEqual(O.signature(O.geometry(["?"]),"/"),[3,2,1,0]);
assert.deepEqual(O.signature(O.geometry(["?"]),"\\"),[1,0,3,2]);
const single=O.geometry(["?"]);
const ray=O.hypothesis(single,"/",0);
assert.equal(ray.exit,3);
assert.deepEqual(ray.steps,[{x:0,y:0,incoming:2,outgoing:3}]);
assert.throws(()=>O.hypothesis(single,"?",0));
assert.throws(()=>O.hypothesis(single,"/",9));
const interior=O.geometry(["??","??"]);
assert(O.walk(interior,O.materialize(interior,"/\\\\/"),0,0,0).cycle);
for(const rows of [[],["?","??"],["x"],["."],["?????????????"]])assert.throws(()=>O.geometry(rows));
for (const s of plates) {
  const state=O.start(s);
  assert.throws(()=>O.probe(state,-1));
  assert.throws(()=>O.probe(state,state.model.g.ports.length));
  assert.throws(()=>O.guess(state,""));
  assert.equal(O.guess(state,s.answer).kind,"open");
  state.model.target.forEach((_,p)=>O.probe(state,p));
  const wrong=state.model.candidates.find(c=>!state.survivors.includes(c));
  assert.equal(O.guess(state,wrong.layout).kind,"conflict");
  if(s.mode==="exact")assert.equal(state.survivors.length,1);
  else {
    assert.equal(state.survivors.length,5);
    state.model.mode="exact";
    assert.equal(O.guess(state,s.answer).kind,"ambiguous");
    state.model.mode="equivalent";
  }
  for(const c of state.survivors)assert.equal(O.guess(state,c.layout).kind,s.mode==="exact"?"exact":"equivalent");
}
process.stdout.write(JSON.stringify(plates.map(audit)));
