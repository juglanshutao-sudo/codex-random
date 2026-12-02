const assert = require('node:assert/strict');
const f = require('../engine.js');
const distances = [1,2,2,3,4];
for (const [i,l] of f.levels.entries()) {
  const route = f.solve(l);
  assert.equal(route.length,distances[i]);
  assert.equal(f.status(l,f.play(l,route)), 'won');
  assert.deepEqual(f.play(l,route),f.play(l,route));
  assert.equal(f.solve({...l,shots:l.shots-1}),null);
  console.log(l.title, route.map(([w,d]) => String.fromCharCode(65+w)+'·'+f.names[d]).join(' → '));
}
const [one,,three] = f.levels;
assert.equal(f.status(one,f.cast(one,f.initial(),0,1).state),'damage');
assert.equal(f.status(one,f.cast(one,f.initial(),0,3).state),'spent');
const bFirst=f.cast(three,f.initial(),1,4).state;
assert.equal(bFirst.awake,1);
assert.equal(bFirst.open,1);
assert.equal(f.status(three,f.play(three,[[0,0],[1,4]])), 'damage');
assert.equal(f.status(three,f.play(three,[[1,4],[0,0]])), 'won');
const cycle=f.compile({radius:1,wells:[[-1,0]],buds:[[-1,1]],reserves:[],shots:1,turns:[[0,0,0],[1,0,3]]});
const echo=f.cast(cycle,f.initial(),0,0);
assert.equal(echo.trace.length,3);
assert.equal(f.status(cycle,echo.state),'spent');
assert.throws(()=>f.cast(one,echo.state,0,0));
assert.throws(()=>f.cast(one,f.initial(),0,6));
const both=f.compile({radius:2,wells:[[-1,0]],buds:[[1,-1]],reserves:[[0,1]],forks:[[0,0]],shots:1});
assert.equal(f.status(both,f.cast(both,f.initial(),0,0).state),'damage');
console.log('PASS: minimum budgets, directional order, failure precedence, dead-end, cycle termination and illegal actions.');

assert.deepEqual(f.cast(three,f.initial(),1,4).endpoints,['0,0']);
assert.deepEqual(f.cast(one,f.initial(),0,3).endpoints,[]);
assert.deepEqual(f.cast(one,f.initial(),0,0).endpoints.sort(),['0,2','2,-2']);
assert.deepEqual(f.advise(three,[]),{kind:'move',well:1,direction:4,buds:1,gates:1});
assert.deepEqual(f.advise(three,[[0,0],[1,4]]),{kind:'rewind',count:2});
assert.deepEqual(f.advise(three,[[1,4],[0,0]]),{kind:'complete'});

// Independent depth-limited recursive reachability oracle for every distinct
// reachable (awakened, open, used, damage) position on the five boards.
let positions=0, moves=0, recoveries=0;
for (const l of f.levels) {
  const memo=new Map(), samples=new Map();
  function reachable(state,history) {
    const key=JSON.stringify(state);
    if (memo.has(key)) return memo.get(key);
    samples.set(key,history);
    const result=f.status(l,state);
    let canWin=result==='won';
    if(result==='playing')for (let w=0; w<l.wells.length; w++)for (let d=0; d<6; d++){
      const wins=reachable(f.cast(l,state,w,d).state,[...history,[w,d]]);
      canWin=canWin||wins;
    }
    memo.set(key,canWin);
    return canWin;
  }
  reachable(f.initial(),[]);
  for (const [key,history] of samples) {
    positions++;
    const s=JSON.parse(key), tip=f.advise(l,history);
    if(tip.kind==='complete'){assert.equal(f.status(l,s),'won');continue;}
    if(tip.kind==='move'){
      moves++;
      assert.equal(memo.get(JSON.stringify(f.cast(l,s,tip.well,tip.direction).state)),true);
      continue;
    }
    assert.equal(tip.kind,'rewind');
    recoveries++;
    for(let n=0; n<=tip.count; n++) {
      const prefix=f.play(l,history.slice(0,history.length-n));
      assert.equal(memo.get(JSON.stringify(prefix)),n===tip.count);
    }
  }
}
console.log(`PASS V3: ${positions} distinct reachable positions; ${moves} actionable hints and ${recoveries} minimum rewinds checked against recursive reachability.`);
