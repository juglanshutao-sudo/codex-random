// 全局胜负树只用已断位置的集合推导合法性，没有使用引擎的区间枚举或 SG 递推。
const assert=require('node:assert/strict');
const E=require('../engine.js');
let checked=0, terminals=0, verified=0;
for (const [level,seed] of [[0,27],[0,0],[0,98],[1,73],[1,24],[2,109],[2,108],[2,999999]]) {
  const start=E.create(level,seed), samples=E.rocks(start), memo=new Map();
  function explore(state) {
    const key=JSON.stringify(samples.map((_,r)=>state.moves.filter(m=>m.r===r).map(m=>m.x).sort((a,b)=>a-b)));
    if(memo.has(key)) return memo.get(key);
    const next=[];
    for(let r=0;r<samples.length;r++) {
      const {n,locks,min}=samples[r];
      const used=state.moves.filter(m=>m.r===r).map(m=>m.x);
      for(let x=1;x<n;x++) {
        if(locks.includes(x) || [0,n,...used].some(p=>Math.abs(x-p)<min)) continue;
        next.push({r,x});
      }
    }
    assert.deepEqual(E.moves(state).map(({r,x})=>({r,x})),next);
    const outcomes=next.map(m=>explore({...state,moves:[...state.moves,m]}));
    const winning=outcomes.includes(false);
    assert.equal(E.value(state)!==0,winning);
    const choice=E.best(state);
    if(winning) {
      assert.equal(outcomes[next.findIndex(m=>m.r===choice.r && m.x===choice.x)],false);
      verified++;
    }
    if(!next.length) {assert.equal(choice,null); terminals++;}
    assert.deepEqual(E.validate(JSON.parse(JSON.stringify(state))),state);
    checked++; memo.set(key,winning);
    return winning;
  }
  console.log('关卡',level+1,'局号',seed,'先手胜',explore(start),'局面',memo.size);
}
const start=E.create(), first=E.best(start);
assert.throws(()=>E.validate({...start,moves:[first,first]}));
assert.throws(()=>E.validate({...start,moves:[{r:0,x:E.rocks(start)[0].locks[0]}]}));
assert.throws(()=>E.validate({...start,moves:[{r:0,x:1}]}));
assert.throws(()=>E.validate({...start,seed:-1}));
assert.throws(()=>E.validate({...start,mode:'other'}));
assert.throws(()=>E.validate({...start,format:'faultline/2'}));
console.log({checked,terminals,verified});
