import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync} from "node:fs";
import {start, step, shortest, replay, unpack, pack, status} from "../engine.mjs";
const levels = JSON.parse(readFileSync(new URL("../levels.json", import.meta.url)));
const first = levels[0];
test("first route and inclusive deadline", () => {
  assert.equal(shortest(first).length, 3);
  const exact = {...first, bags:[{...first.bags[0], due:3}]};
  assert.equal(status(exact, replay(exact, "OTI")), "won");
  assert.equal(status(exact, replay(exact, "WWW")), "lost");
  assert.equal(shortest({...exact, bags:[{...exact.bags[0], due:2}]}), null);
});
test("invalid transfer and invalid replay are atomic", () => {
  const from = start(first);
  assert.equal(step(first, from, "T"), null);
  assert.deepEqual(from, start(first));
  for (const route of ["T", "X", "OTIW", "W".repeat(100)]) {
    assert.throws(() => replay(first, route));
  }
});
test("replay envelope binds revision, level and accepted actions", () => {
  assert.deepEqual(unpack(levels, pack(first, "OT")), {index:0, route:"OT"});
  for(const bad of ["", "x", "CS2/01/OTI", "CS1/../O", "CS1/01/O\nT", "CS1/01/T"]){
    assert.throws(()=>unpack(levels,bad));
  }
});
test("two cargoes cannot enter the same inner slot", () => {
  const l = {bridges:[0],bags:[{start:0,exit:3,due:10},{start:5,exit:3,due:10}]};
  const state = replay(l,"TO");
  assert.equal(step(l,state,"T"),null);
  assert.equal(status(l,state),"playing");
});
test("all chapters fit budget and each returned path ends exactly on a win", () => {
  for(const l of levels){
    const route=shortest(l);
    assert.ok(route);
    assert.equal(status(l,replay(l,route)), "won");
    assert.equal(shortest(l,replay(l,route)), "");
    for(let i=0;i<route.length;i++)assert.equal(shortest(l,replay(l,route.slice(0,i))).length,route.length-i);
  }
});
