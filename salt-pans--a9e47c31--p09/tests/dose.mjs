import assert from "node:assert/strict";
import { advance, mass, replay } from "../model.mjs";

const before = replay("ALBA", ["pump1", "pump0", "pump0"]);
const small = advance(before, "pump1s");
const full = advance(before, "pump1");
for (const state of [small, full]) {
  assert.ok(Math.abs(mass(state) - mass(before)) < 1e-8);
  assert.equal(state.day, 5);
}
assert.equal(Math.floor(small.ponds[2].s), 6);
assert.equal(Math.floor(full.ponds[2].s), 5);
assert.ok(small.ponds[1].w > full.ponds[1].w);
console.log("ALBA day 4 after pump1, pump0, pump0");
for (const [label, state] of [["5 L", small], ["10 L", full]]) {
  console.log(label, state.history.at(-1).result, "Bed crystals", state.ponds[2].s.toFixed(3), "kg; total salt", mass(state).toFixed(3), "kg");
}
console.log("PASS: under dilution, the lighter pump retains one more harvestable kilogram in the beds.");
