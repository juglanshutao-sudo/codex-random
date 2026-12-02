const assert=require('node:assert/strict');
const R=require('../engine.js');
function restricted(day,allow){
  let frontier=[R.start()];
  for(let t=0;frontier.length;t++){
    const next=new Map();
    for(const state of frontier){
      if(R.status(day,state)==="won") return t;
      for(const move of R.moves(day,state).filter(allow)){
        const s=R.step(day,state,move);
        next.set(s.bank+"-"+s.mask,s);
      }
    }
    frontier=[...next.values()];
  }
  return null;
}
const result=R.days.map((d,i)=>{
  const path=R.solve(d);
  assert.ok(path,"Unsolvable day "+i);
  assert.equal(R.status(d,R.replay(i,path)),"won");
  return {day:d.title,shortest:path.length,withoutWaiting:restricted(d,a=>a.type!=="wait"),withoutEmptyCrossing:restricted(d,a=>a.type==="wait"||a.ids.length>0),path};
});
assert.equal(result[2].withoutWaiting,null);
assert.equal(result[2].withoutEmptyCrossing,null);
console.log(JSON.stringify(result,null,2));
