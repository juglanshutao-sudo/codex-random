'use strict';

// Recalculate every integer setting offered by the slider. A switch is counted
// only when the original rain cell drains to a different outlet than one step ago.
const assert = require('node:assert/strict');
const Terrain = require('../src/terrain.js');
const Hydro = require('../src/hydrology.js');

for (const [index, plate] of Terrain.plates.entries()) {
  let baseline, previous, sample;
  const switches = [];
  for (let depth = 0; depth <= plate.maxDepth; depth++) {
    const t = Terrain.make(index, depth);
    const f = Hydro.solve(t.w, t.h, t.heights, t.outlets);
    const basin = f.basin[t.source];
    assert.equal(f.totals[0] + f.totals[1], t.w * t.h);
    assert.equal(Hydro.trace(f.next, t.source).at(-1), t.outlets[basin]);
    if (depth === 0) baseline = f;
    else if (basin !== previous) switches.push(depth);
    if (depth === plate.exampleDepth) {
      let changed = 0;
      for (let i = 0; i < f.basin.length; i++) changed += Number(f.basin[i] !== baseline.basin[i]);
      sample = {depth, changed, areaKm2: changed * t.cellSize ** 2 / 1e6,
        share: changed / f.basin.length, totals: f.totals};
    }
    previous = basin;
  }
  assert.ok(switches.length > 0 && sample.changed > 0);
  console.log(JSON.stringify({plate: plate.name, settings: plate.maxDepth + 1,
    switches, originalTotals: baseline.totals, example: sample}));
}
