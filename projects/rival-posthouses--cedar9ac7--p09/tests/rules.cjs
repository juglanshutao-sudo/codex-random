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
