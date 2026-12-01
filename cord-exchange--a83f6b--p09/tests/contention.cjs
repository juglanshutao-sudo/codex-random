const assert=require("node:assert/strict"), E=require("../engine.js");
let s=E.start(0);
function doOp(type,call,port) {
  const next=E.move(s,{type,call,port});assert.equal(next.error,null);s=next.state;
}
function deny(type,call,port,match) {
  const next=E.move(s,{type,call,port}); assert.match(next.error,match);assert.strictEqual(s,next.state);
}
doOp("answer",0);doOp("patch",0,3);doOp("ring",0);
doOp("answer",1);doOp("patch",1,5);doOp("ring",1);doOp("wait");doOp("wait");
deny("answer",2,undefined,/occupied/);
while(s.calls[1].stage!=="clear")doOp("wait");
doOp("clear",1);doOp("answer",2);deny("patch",2,3,/busy/);
assert.equal(E.lock(s,3).id,0);
doOp("clear",0);doOp("patch",2,3);doOp("ring",2);
while(s.calls[2].stage!=="oneDown")doOp("wait");
deny("clear",2,undefined,/both/);assert.equal(E.lock(s,3).id,2);
doOp("wait");doOp("clear",2);
console.log(JSON.stringify({served:3,beats:s.beat,rejected:["no free pair","destination occupied","far party still connected"],lastEvent:s.events.at(-1)},null,2));
