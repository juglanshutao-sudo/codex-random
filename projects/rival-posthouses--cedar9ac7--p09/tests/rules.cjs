const assert=require('node:assert/strict');
const g=require('../engine.js');
const outcomes=new Set();
let shifts=0, ties=0, fatigue=0;
for(const policy of Object.keys(g.policies)) for(let seed=1;seed<=35;seed++){
  let log=g.record('QA-'+seed,policy), freshTotal=0;
  for(let i=0;i<6;i++){
    const d=g.state(log).desk, cap=d.capacity[0];
    const a=(i*3+seed)%(cap+1), b=(i+seed)%(cap-a+1), bid=[a,b,cap-a-b];
    assert(g.validBid(d.rival,d.capacity[1]));
    const h=g.state(g.submit(log,bid)).history.at(-1);
    assert.deepEqual(h.rival,d.rival);
    freshTotal+=g.sum(h.fresh);
    assert.equal(g.sum(h.afterScore)+g.sum(h.afterCarry),freshTotal);
    for(let j=0;j<3;j++) {
      assert.equal(h.outcomes[j],Math.sign(bid[j]-d.rival[j]));
      assert.equal(h.afterCarry[j],h.outcomes[j]===0?d.loads[j]:0);
    }
    assert.equal(h.afterCapacity[0],8-Math.max(0,Math.max(...bid)-3));
    if (g.sum(h.afterCarry)) ties++; if(h.afterCapacity[0]<8) fatigue++;
    log=g.submit(log,bid); shifts++;
  }
  const st=g.state(log); assert(st.done); outcomes.add(Math.sign(st.score[0]-st.score[1]));
  assert.deepEqual(g.report(log),g.report(JSON.parse(JSON.stringify(log))));
  assert.throws(()=>g.submit(log,[0,0,0]));
}
for(const bid of [[-1,2,1],[8,1,0],[1.1,0,0],[0,0],Array(3)]) assert.equal(g.validBid(bid,8),false);
for(const bad of [null,{}, {...g.record(),bids:Array(7).fill([0,0,0])}, {...g.record(),seed:null},{...g.record(),policy:'other'}]) assert.throws(()=>g.state(bad));
console.log(JSON.stringify({shifts,ties,fatigue,outcomes:[...outcomes]}));
const first=g.state(g.submit(g.record(),[4,2,1])).history[0];
const saved=JSON.stringify(first);
const alternatives=g.transferOptions(first);
const move=alternatives.find(x=>x.from===2 && x.to===1);
assert.deepEqual(move.bid,[4,3,0]);
assert.deepEqual(move.gains,[5,3]);
assert.deepEqual(move.outcomes,[1,1,-1]);
assert.equal(move.nextCapacity,7);
for(const alt of alternatives){
  const actual=g.state(g.submit(g.record(),alt.bid)).history[0];
  assert.deepEqual(alt.gains,actual.gains);
  assert.deepEqual(alt.outcomes,actual.outcomes);
}
assert.equal(JSON.stringify(first),saved);
console.log('One-point transfers compared to real resubmission:', alternatives.length);
// Is next-shift fatigue ever decisive? Two opening bids win/draw/lose
// the same routes, but leave different budgets for a fixed second shift.
function bestMargin(budget, rival, loads){
  let best=-Infinity;
  for(let a=0;a<=budget;a++)for(let b=0;b<=budget-a;b++)for(let c=0;c<=budget-a-b;c++){
    const bid=[a,b,c];
    best=Math.max(best,loads.reduce((v,n,i)=>v+n*Math.sign(bid[i]-rival[i]),0));
  }
  return best;
}
for(const opening of [[4,2,2],[5,1,2]]) assert.deepEqual(opening.map((n,i)=>Math.sign(n-[3,3,2][i])),[1,-1,0]);
assert.equal(bestMargin(8-g.fatigue([4,2,2]),[0,2,6],[1,2,5]),3);
assert.equal(bestMargin(8-g.fatigue([5,1,2]),[0,2,6],[1,2,5]),-2);
console.log('Equal opening margin +1; final best margins after fatigue: +4 or -1.');
