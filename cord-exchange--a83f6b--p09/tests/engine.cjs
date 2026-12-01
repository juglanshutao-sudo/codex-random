const assert = require("node:assert/strict");
const E = require("../engine.js");
function serve(shift) {
  let s = E.start(shift), peak=0, blocked=0;
  while(!E.finished(s) && s.beat<100) {
    const find = state => s.calls.find(c=>c.stage===state);
    const available = s.calls.filter(c=>c.stage==="heard" && !E.lock(s,c.to)).sort((a,b)=>a.due-b.due)[0];
    const c = find("patched") || available || find("clear") || (E.freePair(s)!==undefined && find("calling"));
    const types={patched:"ring", heard:"patch", clear:"clear", calling:"answer"};
    if(s.calls.some(c=>c.stage==="heard" && E.lock(s,c.to))) blocked++;
    const a=c?{type:types[c.stage],call:c.id,...(c.stage==="heard"?{port:c.to}:{})}:{type:"wait"};
    const next=E.move(s,a); assert.equal(next.error,null); s=next.state;
    peak=Math.max(peak,s.calls.filter(c=>c.circuit!==null).length);
    for(let p=0;p<6;p++) {
      const call=E.lock(s,p);
      if(call) assert.notEqual(call.stage,"queued");
    }
  }
  assert(s.calls.every(c=>c.stage==="done"));
  assert.deepEqual(E.replay(shift,s.actions),s);
  return {shift:E.shifts[shift].name, beats:s.beat, served:s.calls.length, peak, blocked, callbacks:s.calls.reduce((n,c)=>n+c.retries,0),actions:s.actions};
}
let s=E.start(0);const ans=E.move(s,{type:"answer",call:0}).state;
assert.strictEqual(E.move(ans,{type:"patch",call:0,port:1}).state,ans);
assert.strictEqual(E.move(ans,{type:"clear",call:0}).state,ans);
let moves=0;while(!E.finished(s)&&moves++<100)s=E.move(s,{type:"wait"}).state;
assert(s.calls.every(c=>c.stage==="missed" && c.retries===1));
assert.throws(()=>E.replay(0,[{type:"patch",call:0,port:3}]));
const report={perfect:[serve(0),serve(1)], unattended:{beats:s.beat,missed:s.calls.length}};
console.log(JSON.stringify(report,null,2));
