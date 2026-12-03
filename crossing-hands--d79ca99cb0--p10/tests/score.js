"use strict";
const assert=require("node:assert/strict");
const H=require("../engine.js"), routes=require("../levels.js"), S=require("../score.js");
function score(index, ids) {
  const level=routes[index],states=H.trace(level,ids);
  return S.cardEvents(states.at(-2),states.at(-1),level.deck[ids.at(-1)]);
}
const [e1,e2,finish]=score(3,[1,4]);
assert.deepEqual([e1.time,e2.time],["3/16","15/16"]);
assert.deepEqual([e1.location,e2.location],["05 → 06 (1/2 of the way)","11 → 00 (1/2 of the way)"]);
assert.deepEqual(e1.before,[0,1]);assert.deepEqual(e1.load,[1,0]);
assert.deepEqual(e2.before,e1.load);assert.deepEqual(e2.load,[0,1]);
assert.equal(finish.detail,"Parcel stamped at 11 by red");
const [handoff,stamp]=score(2,[2,4]);
assert.equal(handoff.time,"1");assert.equal(handoff.location,"stop 00");
assert.deepEqual(handoff.load,[0,1]);assert.deepEqual(handoff.progress,[0,0]);
assert.deepEqual(stamp.progress,[1,0]);assert.equal(stamp.detail,"Letter stamped at 00 by blue");
const ordinary=score(0,[0]);assert.equal(ordinary.length,1);
const last=score(0,[1,0]).at(-1);assert.deepEqual(last.load,[null,null]);
console.log("BE times, seam addresses, both intermediate owners, CE exchange-before-stamp, no meeting, empty loads: PASS");
