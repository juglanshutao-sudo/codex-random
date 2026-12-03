"use strict";
const assert=require("node:assert/strict"),m=require("../src/model"),{harbour:a,compass:b}=m.cases;
for(const [c,h,holes,top] of [[a,"LR",[[35,19],[65,19],[135,19]],"R−"],[a,"RL",[[35,19],[65,19],[135,19]],"L−"],[b,"D",[[31,61],[61,31]],"E−"],[b,"U",[[19,49],[31,61]],"W−"]]){
  assert.deepEqual(m.inspect(c,h).holes,holes);assert.equal(m.inspect(c,h).top,top);
  for(const a of Object.values(c.axes))for(const p of holes)assert.deepEqual(m.reflect(m.reflect(p,a),a),p);
  console.log(c.name,h,m.inspect(c,h));
}
for(const c of [a,b]){assert.equal(m.judge(c,1).filter(r=>!r.firstConflict).length,2);assert.equal(m.judge(c,2).filter(r=>!r.firstConflict).length,1);}
assert.throws(()=>m.inspect(a,"RL",[50,20]),/边界/);assert.throws(()=>m.inspect(a,"LL"),/动作卡/);
assert.throws(()=>m.inspect(a,"LR",[1,1]),/纸包外/);assert.throws(()=>m.judge(a,3),/阶段/);
const impossible={...a,clues:[{id:"X",kind:"count",value:4},a.clues[1]]};
assert(m.judge(impossible,2).every(r=>r.firstConflict.id==="X"));
console.log("Verified two-stage ambiguity, both independent inverses, invalid folds, packet edge, outside and unsatisfiable evidence.");
