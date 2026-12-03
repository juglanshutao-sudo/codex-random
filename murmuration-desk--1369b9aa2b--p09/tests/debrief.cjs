const assert=require('node:assert/strict');
const {levels,run,count}=require('../flock.js');
const {frames,report}=require('../debrief.js');
const survey=require('../evidence/v0-routes.json');
levels.forEach((l,i)=>{
  for(const path of [survey[i].witness,l.winds.map(()=>0)]){
    const r=report(l,path),alt=r.alternative;
    assert.equal(r.score,count(run(l,path)));
    assert.equal(r.gates.map(g=>g.landed).reduce((a,b)=>a+b),r.score);
    for(const g of r.gates){
      const approaching=r.history[g.at-1].birds.filter(b=>!b.roost).length;
      assert.equal(approaching,g.above.length+g.below.length+g.landed);
      assert.ok([...g.above,...g.below].every(n=>n>0));
    }
    assert.ok(alt && alt.changed.length>=1 && alt.changed.length<=2);
    assert.deepEqual(alt.changed.map(d=>d.to),alt.changed.map(d=>alt.actions[d.turn-1]));
    assert.equal(alt.score,count(run(l,alt.actions)));
    assert.deepEqual(frames(l,alt.actions).at(-1),run(l,alt.actions));
    console.log(l.name,JSON.stringify({route:path,actual:r.score,alternative:alt.score,changes:alt.changed,checkpoints:r.gates}));
  }
});
const twoMoves=[0,0,0,1,1], level=levels[0], actual=count(run(level,twoMoves));
const changedPair=report(level,twoMoves).alternative;
assert.equal(actual,0);
assert.equal(changedPair.changed.length,2);
assert.equal(changedPair.score,8);
for(let step=0;step<twoMoves.length;step++) for(let action=0;action<4;action++){
  let variant=[...twoMoves];variant[step]=action;
  if(variant.filter(Boolean).length<=level.flags)assert.ok(count(run(level,variant))<=actual);
}
console.log('Two-edit regression: no legal one-edit improvement; jointly replacing moves 4 and 5 takes 0 to 8.');
