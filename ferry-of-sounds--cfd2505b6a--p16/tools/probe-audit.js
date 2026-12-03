"use strict";
const assert = require("node:assert/strict");
const {cases, compareProbes, hypotheses} = require("../engine.js");
const results = cases.map(c => {
  const model = hypotheses(c, c.base.concat(c.ask))[0];
  const hidden = {ask:c.ask.map(([gloss, root]) => [gloss,root])};
  let checked = 0;
  for (const a of c.cards) {
    for (const b of c.cards.filter(id => id !== a)) {
      const probes = compareProbes(c, [a,b]);
      const reverse = compareProbes(c, [b,a]);
      assert.deepEqual(compareProbes(hidden,[a,b]),probes);
      probes.forEach((p,i) => {
        assert.deepEqual(p.paths[0],reverse[i].paths[1]);
        assert.equal(p.splits,reverse[i].splits);
      });
      checked += probes.length;
    }
  }
  const scope = compareProbes(c,model);
  assert.equal(scope.filter(p=>p.splits).length,c.target===2 ? 0 : 1);
  return {case:c.name, checked, model, probes:scope};
});
console.log(JSON.stringify(results,null,2));
