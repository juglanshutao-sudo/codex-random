const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {fresh,replay}=require('./game.js');
const examples=fs.readdirSync(path.join(__dirname,'../examples')).sort().map(f=>JSON.parse(fs.readFileSync(path.join(__dirname,'../examples',f))));
assert.deepEqual(examples.map(l=>replay(l).score),[{A:26,B:5},{A:15,B:6},{A:10,B:16}]);

// Independent oracle assigns each plate directly to an owner from the current
// and next trick winners. It never maintains an escrow slot or incremental score.
function oracle(log){
  const wins=log.rounds.map((r,i)=>{
    if(r.a!==r.b)return r.a>r.b?'A':'B';
    const earlierTies=log.rounds.slice(0,i).filter(k=>k.a===k.b).length;
    return earlierTies%2===0?log.seal:log.seal==='A'?'B':'A';
  });
  let score={A:0,B:0},pending=0;
  for(const [i,r] of log.rounds.entries()){
    const value=log.order[i],owner=wins[i];
    if(r.action==='bank'){score[owner]+=value;continue;}
    if(!wins[i+1]){pending=value;continue;}
    if(r.action===wins[i+1])score[owner]+=2*value;
    else score[owner==='A'?'B':'A']+=value;
  }
  return {score,pending};
}
function perms(xs){return xs.length?xs.flatMap(x=>perms(xs.filter(y=>x!==y)).map(z=>[x,...z])):[[]];}
let count=0;
for(const a of perms([1,2,3]))for(const b of perms([1,2,3]))for(const seal of ['A','B'])
for(const x of ['bank','A','B'])for(const y of ['bank','A','B'])for(const z of ['bank','A','B']){
  const log=fresh([4,2,6,1,5,3],seal);
  for(const [i,action] of [x,y,z].entries()){
    log.rounds.push({a:a[i],b:b[i],action});
    const actual=replay(log),expected=oracle(log);
    assert.deepEqual(actual.score,expected.score);assert.equal(actual.rack?.value||0,expected.pending);count++;
  }
}
const bad=structuredClone(examples[0]);
bad.rounds[1].a=bad.rounds[0].a;assert.throws(()=>replay(bad));
assert.throws(()=>replay({...examples[0],order:[1,1,2,3,4,5]}));
assert.throws(()=>replay({...examples[0],seal:'X'}));
const last=structuredClone(examples[0]);last.rounds[5].action='B';assert.throws(()=>replay(last));
console.log('Independent plate-level oracle:',count,'prefix checks. Three known end scores verified. Invalid order, seal, repeated bid and final hang rejected.');

const {compareDecision}=require('./game.js');
const sample=examples[0],snapshot=JSON.stringify(sample);
const d2=compareDecision(sample,2);
assert.deepEqual(d2.possible,{A:8,B:8});
assert.deepEqual(d2.alternatives.map(a=>a.marginChange),[4,6,0]);
assert.deepEqual(compareDecision(sample,5).possible,{A:0,B:1});
assert.throws(()=>compareDecision({...sample,rounds:sample.rounds.slice(0,4)},2));
assert.throws(()=>compareDecision(sample,6));
let comparisons=0;
for(const log of examples){
  for(let round=1;round<=5;round++){
    const check=compareDecision(log,round);
    assert.equal(check.possible.A+check.possible.B,(6-round)**2);
    for(const alt of check.alternatives){
      const changed=structuredClone(log);
      changed.rounds[round-1].action=alt.action;
      assert.deepEqual(alt.score,oracle(changed).score);
      comparisons++;
    }
  }
}
assert.equal(JSON.stringify(sample),snapshot);
console.log(comparisons,'alternative scores independently checked; original transcript preserved.');
