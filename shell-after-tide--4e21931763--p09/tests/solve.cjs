const assert = require("node:assert/strict");
const E = require("../engine.js");
const annotated = [[".",".","."],["B1","A2","."],["A>",".","B3"]];
function checkState(level, s) {
  const ids = [...s.held, ...s.spent].sort((a,b)=>a-b);
  assert.deepEqual(ids,Array.from({length:6+s.t*2},(_,i)=>i));
  assert.deepEqual(s.q.flat().sort((a,b)=>a-b),[0,1,2,3,4,5]);
  assert.equal(s.held.length,6);
}
E.levels.forEach((l,i)=>{
  let leaves=0, low=Infinity, high=-Infinity, crossFree=0;
  const first=new Map(), outcomes=[];
  function visit(s,history) {
    checkState(l,s);
    if (s.t===l.tides.length) {
      leaves++;
      const value=E.score(l,s);
      outcomes.push({history,value});
      high=Math.max(high,value); low=Math.min(low,value);
      if(!history.some(a=>a.includes(">")))crossFree=Math.max(crossFree,value);
      const record=first.get(history[0]);
      record.final=Math.max(value,record.final);
      return;
    }
    for(const a of E.actions(s)){
      const {state:next,trace}=E.run(l,s,a);
      for(const pool of [0,1]){
        const visits=trace.filter(e=>e.pool===pool);
        visits.slice(1).forEach((e,k)=>assert.equal(e.offered,visits[k].old));
        assert.ok(visits.slice(0,-1).every(e=>e.accepts));
      }
      assert.ok(E.score(l,next)>=E.score(l,s));
      if(!s.t)first.set(a,{now:E.score(l,next),final:0});
      visit(next,[...history,a]);
    }
  }
  const init=E.initial(l); visit(init,[]);
  const prefixes=new Set(outcomes.flatMap(o=>[0,1,2].map(t=>JSON.stringify(o.history.slice(0,t)))));
  for(const key of prefixes){
    const prefix=JSON.parse(key), state=E.replay(l,prefix);
    const options=E.alternatives(l,state);
    assert.deepEqual(options.map(o=>o.action),E.actions(state));
    for(const o of options){
      const expected=outcomes.filter(x=>[...prefix,o.action].every((a,k)=>x.history[k]===a));
      assert.equal(o.ceiling,Math.max(...expected.map(x=>x.value)));
      assert.equal(o.immediate,E.score(l,E.run(l,state,o.action).state));
      assert.equal(E.score(l,E.replay(l,[...prefix,...o.path])),o.ceiling);
    }
  }
  const f=[...first.values()], g=Math.max(...f.map(x=>x.now));
  const greedy=Math.max(...f.filter(x=>x.now===g).map(x=>x.final));
  assert.equal(E.score(l,E.replay(l,annotated[i])),60); assert.equal(high,60);
  if(i) assert.ok(greedy<high);
  if(i===2) assert.ok(crossFree<high);
  assert.throws(()=>E.run(l,init,"B9"));
  assert.throws(()=>E.run(l,E.replay(l,annotated[i]),"."));
  console.log(JSON.stringify({level:l.title,leaves,low,high,bestWhenFirstTurnGreedy:greedy,bestWithoutPoolTransfer:crossFree,annotated:annotated[i]}));
});
