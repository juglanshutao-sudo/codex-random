// Breadth-first search checks every legal order until a terminal state is reached.
const assert=require("node:assert/strict");
const E=require("../engine.js"), reference=require("../benchmark.js");

function nextActions(s) {
  const actions=[{type:"wait"}];
  const types={calling:"answer",heard:"patch",patched:"ring",clear:"clear"};
  for(const c of s.calls) {
    const type=types[c.stage];
    if(type) actions.push({type,call:c.id,...(type==="patch"?{port:c.to}:{})});
  }
  return actions;
}
function earliest(firstCaller,allowCallback) {
  let level=[E.move(E.start(2),{type:"answer",call:firstCaller}).state];
  let expanded=0;
  while(level.length){
    const seen=new Set(), next=[];
    for(const s of level) {
      expanded++;
      for(const action of nextActions(s)){
        const {state:t,error}=E.move(s,action);
        if(error || t.calls.some(c=>c.stage==="missed" || (!allowCallback && c.retries)))continue;
        if(E.finished(t))return {beats:t.beat,callbacks:t.calls.reduce((n,c)=>n+c.retries,0),expanded,actions:t.actions};
        // Only cleared calls remain live indefinitely. No all-served optimum needs
        // to idle after the last arrival with every nonterminal circuit clear.
        if(t.calls.every(c=>["done","clear"].includes(c.stage)) && action.type==="wait") continue;
        const id=JSON.stringify(t.calls.map(c=>[c.stage,c.due,c.until,c.circuit,c.retries,c.at]));
        if(!seen.has(id)){seen.add(id);next.push(t);}
      }
    }
    level=next;
  }
  return {beats:null,expanded};
}
const fast=earliest(1,false), late=earliest(0,true), impossible=earliest(0,false);
assert.equal(impossible.beats,null);
assert.equal(fast.beats,22);assert.equal(late.beats,24);
assert(late.callbacks>0);
const r=E.replay(2,reference);
assert(E.finished(r));assert(r.calls.every(c=>c.stage==="done"&&!c.retries));assert.equal(r.beat,fast.beats);
console.log(JSON.stringify({stationFirst:fast,postOfficeFirst:late,postOfficeFirstWithoutCallbacks:impossible},null,2));
