'use strict';
const assert=require('node:assert/strict'), L=require('../engine'), S=require('../samples');
const oracle=require('../evidence/v0-traces.json');
const clone=structuredClone;
let traced=0,undoCrosses=0,known=0;
for(const [word,expected] of Object.entries(oracle)){
  const c={...S.cloth,pins:[{name:'参考',start:1,ops:word}],observations:[],checks:[]};
  for(const h of L.solve(c).all){
    assert.deepEqual(h.states.map(row=>row.map(L.identity).join('')),expected[h.skip]);
    let now=h.states.at(-1).map(L.identity);
    for(const card of L.reverseCards(c,h)){
      for(const cross of card.crossings){
        const {from,to,over,under,direction}=cross;
        assert.equal(now[from-1],over);
        assert.equal(now[to-1],under);
        assert.equal(direction,from<to?'左压右':'右压左');
        [now[from-1],now[to-1]]=[now[to-1],now[from-1]];
        undoCrosses++;
      }
      assert.deepEqual(now,card.after);
    }
    assert.equal(now.join(''),'ABCD'); traced++;
  }
}
assert.deepEqual(L.solve(S.double).candidates.map(h=>h.skip),[1,5]);
const check=L.solve(S.double).next;
assert.equal(check.worst,1);assert.deepEqual(check.groups,[['B',1],['C',1]]);
for(const [val,skip] of [['B',1],['C',5]]){
  const c=clone(S.double);c.observations.push({...check.q,value:val});
  assert.deepEqual(L.solve(c).candidates.map(h=>h.skip),[skip]);known++;
}
const mono=clone(S.mono);
assert.equal(L.solve(mono).candidates.length,6);assert.equal(L.solve(mono).next,null);
mono.checks=Array.from({length:20},(_,i)=>({step:1+Math.floor(i/4),mode:'color',slot:i%4+1}));
assert.equal(L.solve(mono).next,null);
mono.checks.push({step:2,mode:'topColor',slot:2});
assert.deepEqual(L.solve(mono).next.groups,[['亚麻',5],['无交叉',1]]);
const t=L.solve(S.cloth).correct;
assert.deepEqual(t.layers[1].map(x=>[x.over,x.under]),[[1,2]]);
assert.deepEqual(t.layers[2].map(x=>[x.over,x.under]),[[2,0],[3,1]]);
assert.deepEqual(t.layers[3].map(x=>[x.over,x.under]),[[0,3]]);
assert.deepEqual(L.solve(S.six).candidates.map(x=>x.skip),[0,3]);
assert.equal(L.solve(S.six).next.worst,1);
const contradiction=clone(S.double);contradiction.observations[1].value='D';
assert.equal(L.solve(contradiction).candidates.length,0);
for(const bad of [
 {...S.cloth,schema:'wrong'}, {...S.cloth,confirmed:8},
 {...S.cloth,pins:[{name:'例',start:2,ops:'CT'}]},
 {...S.cloth,observations:[{step:1,mode:'direction',slot:2,value:'无交叉'}]},
 {...S.cloth,checks:[null]}, {...S.cloth,colors:Array(4).fill('__proto__')}
]) assert.throws(()=>L.validate(bad));
// Exhaustively compare the chosen worst-case bucket against all reachable checks.
let partitions=0;
for(const c of Object.values(S)){
  const r=L.solve(c), observed=new Set(c.observations.map(L.key)), scores=[];
  for(const q of c.checks.filter(x=>!observed.has(L.key(x)))){
    const vals=r.candidates.map(h=>L.observe(c,h,q));
    const counts=[...new Set(vals)].map(v=>vals.filter(x=>x===v).length);
    const score=Math.max(...counts);
    if(counts.length && score<r.candidates.length) scores.push(score);
    partitions++;
  }
  assert.equal(r.next?.worst??Infinity,Math.min(...scores));
}
console.log(JSON.stringify({oracleHistories:traced,reverseCrossings:undoCrosses,adaptiveBranches:known,comparedPartitions:partitions,double:[1,5],mono:6,six:[0,3],contradiction:0,result:'PASS'},null,2));
