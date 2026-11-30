"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const Terrain = require("../src/terrain.js");
const Hydro = require("../src/hydrology.js");

for (const [index, plate] of Terrain.plates.entries()) {
  test(plate.name + " captures an upstream catchment when the pass is lowered", () => {
    const initial = Terrain.make(index, 0);
    const example = Terrain.make(index, plate.exampleDepth);
    const starting = Hydro.solve(initial.w, initial.h, initial.heights, initial.outlets);
    const captured = Hydro.solve(example.w, example.h, example.heights, example.outlets);
    const initialOutlet = starting.basin[initial.source];
    const finalOutlet = captured.basin[example.source];
    assert.notEqual(initialOutlet, finalOutlet);
    const area = initial.w * initial.h;
    let changed = 0;
    for (let i = 0; i < area; i++) {
      if (starting.basin[i] !== captured.basin[i]) changed++;
    }
    assert.ok(changed / area >= 0.05);
    assert.ok(captured.totals[finalOutlet] - starting.totals[finalOutlet] >= 0.05 * area);
    assert.equal(Hydro.trace(starting.next, initial.source).at(-1), initial.outlets[initialOutlet]);
    assert.equal(Hydro.trace(captured.next, example.source).at(-1), example.outlets[finalOutlet]);
  });

  test(plate.name + " incises the pass continuously and returns independent grids", () => {
    const zero = Terrain.make(index, 0);
    const half = Terrain.make(index, plate.maxDepth / 2);
    const full = Terrain.make(index, plate.maxDepth);
    assert.equal(full.heights.length, full.w * full.h);
    assert.ok(Math.abs(zero.heights[zero.pass] - full.heights[full.pass] - plate.maxDepth) < 1e-8);
    for (let i = 0; i < full.heights.length; i++) {
      assert.ok(full.heights[i] <= zero.heights[i]);
      assert.ok(Math.abs(half.heights[i] - (zero.heights[i] + full.heights[i]) / 2) < 1e-8);
    }
    zero.heights.fill(-1);
    assert.ok(Terrain.make(index, 0).heights[0] > 0);
  });
}
