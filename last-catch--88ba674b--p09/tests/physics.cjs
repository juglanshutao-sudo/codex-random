'use strict';
const assert = require('node:assert/strict');
const E = require('../engine.js');
const report = {clock:E.HZ, cases:[]};
for(const [i,act] of E.acts.entries()){
  const {arms,drops} = E.cues(act), windows=arms.map(v=>[v,v+E.MAX_REACH]);
  const rates = [30,60,120].map(rate=>{
    const s=E.starter(act);
    for(let frame=0;s.status==='running';frame++)
      for(let j=0;j<E.HZ/rate;j++) E.step(act,s,windows,drops);
    return {rate,result:s.status,tick:s.tick,contacts:s.marks.map(m=>m.tick)};
  });
  assert(rates.every(r=>r.result==='won'));
  assert(rates.every(r=>JSON.stringify(r.contacts)===JSON.stringify(rates[0].contacts)));
  const late=E.perform(act,windows.map(([a,b])=>[a+E.BEAT,b+E.BEAT]),drops);
  if(i===0) assert.equal(late.status,'miss');
  const omitted=E.perform(act,[],drops);
  assert.equal(omitted.status,'miss');
  const idle=E.perform(act,windows,[]);
  assert.equal(idle.reason,'没有放手');
  const fast=E.perform({...act,speedLimit:0},windows,drops);
  assert.equal(fast.status,'miss');
  report.cases.push({act:i+1,name:act.name,windows,drops,rates,oneBeatLater:{status:late.status,reason:late.reason,closest:late.nearest},empty:omitted.reason,zeroRelativeSpeedLimit:fast.reason});
}
assert.equal(E.segment({x:-30,y:0},{x:30,y:0},{x:0,y:0},{x:0,y:0}).distance,0);
assert.equal(E.segment({x:-30,y:14.1},{x:30,y:14.1},{x:0,y:0},{x:0,y:0}).distance,14.1);
assert.deepEqual(E.insideDisc(-20,0,40,0,10),[.25,.75]);
assert.equal(E.insideDisc(-20,11,40,0,10),null);
assert.deepEqual(E.insideDisc(-20,0,10,0,10),[1,1]);
assert.equal(E.isOpen([[60,80]],80),false);
assert.equal(E.isOpen([[60,80]],60),true);
report.sweptFixture='0 px at mid-step; 14.1 px offset stays outside; half-open catcher window';
console.log(JSON.stringify(report,null,2));
