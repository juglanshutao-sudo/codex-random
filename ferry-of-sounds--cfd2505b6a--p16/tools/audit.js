"use strict";
const assert = require("node:assert/strict");
const F = require("../engine.js");
const report = F.cases.map((c,i) => {
  const start = F.hypotheses(c,c.base);
  const end = F.hypotheses(c,c.base.concat(c.ask));
  assert.equal(start.length,2);
  assert.equal(end.length,i === 2 ? 2 : 1);
  const probes = c.ask.map(row => ({word:row[1], alternatives:start.map(s=>F.read(row[1],s))}));
  const distinctive = probes.filter(p=>new Set(p.alternatives).size>1);
  assert.equal(distinctive.length,i === 2 ? 0 : 1);
  const roots = [...c.base,...c.ask,...c.seal].map(r=>r[1]);
  assert.equal(roots.length,new Set(roots).size);
  for (const r of c.seal) {
    assert.ok(r[3].includes(r[2]));
    for (const chain of end) assert.equal(F.read(r[1],chain),r[2]);
  }
  return {case:c.name, before:start, after:end, probes, sealed:c.seal.map(r=>[r[1],r[2]])};
});
assert.deepEqual(F.step(["a","a","a"],["","a","i","a",""]),["a","i","i"]);
assert.deepEqual(F.step(["ch","h"],["","h","s","#",""]),["ch","h"]);
assert.deepEqual(F.step(["m"], F.rules.close),["n"]);
console.log(JSON.stringify({cases:report,checks:["snapshot","digraph","single-token boundary"]},null,2));
