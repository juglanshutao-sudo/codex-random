"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { performance } = require("node:perf_hooks");
const vm = require("node:vm");

const source = ["logic.js", "decoder.js"].map((file) =>
  fs.readFileSync(path.join(__dirname, "..", "src", file), "utf8")
).join("\n");
const { PLANS, Protocol, Decoder } = vm.runInThisContext(
  `{\n${source}\n;({ PLANS, Protocol, Decoder })\n}`, { filename: "protocol-sources.js" }
);

function freezeGrid(grid) {
  for (const row of grid) Object.freeze(row);
  return Object.freeze(grid);
}

function checkGrid(grid, n, label) {
  assert(Array.isArray(grid) && grid.length > 0, label);
  for (const row of grid) {
    assert.equal(row.length, n, label);
    assert(row.every((value) => [-1, 0, 1].includes(value)), label);
    assert.equal(row.reduce((sum, side) => sum + side, 0), 0, `${label} unequal pans`);
  }
}

// Compare pan masses directly. Genuine pieces weigh ten units and the odd
// piece weighs nine or eleven. Each simulated secret experiences every row.
function physicalWorlds(grid, n) {
  const worlds = [];
  for (let coin = 0; coin < n; coin++) {
    for (const sign of [-1, 1]) {
      const word = grid.map((row) => {
        let left = 0;
        let right = 0;
        for (const [index, position] of row.entries()) {
          const mass = index === coin ? 10 + sign : 10;
          if (position === 1) left += mass;
          if (position === -1) right += mass;
        }
        return Math.sign(left - right);
      });
      worlds.push({ coin, sign, word });
    }
  }
  return worlds;
}

function worldKey(world) {
  return `${world.coin}/${world.sign}`;
}

function differingRows(a, b) {
  return a.word.flatMap((value, r) => value === b.word[r] ? [] : [r]);
}

function observe(worlds, missing) {
  const groups = new Map();
  for (const world of worlds) {
    const key = world.word.filter((_, r) => r !== missing)
      .map((value) => ["-", "=", "+"][value + 1]).join("");
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(world);
  }
  const sizes = [...groups.values()].map((group) => group.length);
  return {
    groups, unique: sizes.filter((size) => size === 1).length,
    pairs: sizes.reduce((sum, size) => sum + size * (size - 1) / 2, 0),
  };
}

function assertWorlds(actual, expected, label) {
  assert(Array.isArray(actual), label);
  const normalized = (items) => items.map(({ coin, sign, word }) => ({
    coin, sign, word: word.map((value) => value === 0 ? 0 : value),
  })).sort((a, b) => a.coin - b.coin || a.sign - b.sign);
  assert.deepEqual(normalized(actual), normalized(expected), label);
}

function checkExport(plan, grid, minDistance, observations, label) {
  // Verify the JSON representation that a recipient can actually read.
  const out = JSON.parse(JSON.stringify(Decoder.build(plan, grid)));
  assert.equal(out.format, "oddweight-protocol-v1", label);
  assert.equal(out.title, plan.title, label);
  assert.deepEqual(out.placements, grid, label);
  assert.equal(out.minDistance, minDistance, label);
  assert.equal(out.robust, minDistance >= 2, label);
  assert(Array.isArray(out.dictionary), label);

  const remaining = new Map();
  const rows = grid.map((_, row) => row + 1);
  for (const [index, observed] of observations.entries()) {
    const missing = index === 0 ? null : index;
    for (const [key, group] of observed.groups) {
      remaining.set(JSON.stringify([missing, key]), {
        rows: rows.filter((r) => r !== missing),
        candidates: group.map(({ coin, sign }) => [coin + 1, sign === 1 ? "heavy" : "light"]),
      });
    }
  }
  for (const entry of out.dictionary) {
    const key = JSON.stringify([entry.missing, entry.key]);
    // JSON stringification turns undefined array elements into null.
    assert(Object.hasOwn(entry, "missing") && Object.hasOwn(entry, "key"), label);
    assert(remaining.has(key), `${label} unexpected or duplicate decoder entry ${key}`);
    const expected = remaining.get(key);
    remaining.delete(key);
    assert.deepEqual(entry.rows, expected.rows, `${label} exported row numbering`);
    const sortCandidates = (values) => values.sort((a, b) => a[0] - b[0] || a[1].localeCompare(b[1]));
    assert.deepEqual(
      sortCandidates(entry.candidates.map(({ piece, direction }) => [piece, direction])),
      sortCandidates(expected.candidates), `${label} exported candidates`
    );
  }
  assert.equal(remaining.size, 0, `${label} missing decoder entries`);
  return out.dictionary.length;
}

function verifyGrid(plan, grid, label) {
  checkGrid(grid, plan.n, label);
  freezeGrid(grid);
  const worlds = physicalWorlds(grid, plan.n);
  const byID = new Map(worlds.map((world) => [worldKey(world), world]));
  let minDistance = Infinity;
  for (let i = 0; i < worlds.length; i++) {
    for (let j = 0; j < i; j++) {
      minDistance = Math.min(minDistance, differingRows(worlds[i], worlds[j]).length);
    }
  }
  const observations = [-1, ...grid.keys()].map((r) => observe(worlds, r));
  const rowPairs = observations.slice(1).map(({ pairs }) => pairs);
  assert.equal(minDistance >= 2, rowPairs.every((pairs) => pairs === 0), label);

  for (const [index, expected] of observations.entries()) {
    const a = Protocol.analyze(grid, index - 1);
    assertWorlds(a.worlds, worlds, `${label} physical worlds`);
    assert.equal(a.minDistance, minDistance, label);
    assert.equal(a.robust, minDistance >= 2, label);
    assert.equal(a.unique, expected.unique, label);
    assert.equal(a.collisionPairs, expected.pairs, label);
    assert.deepEqual(a.rowPairs, rowPairs, label);
    assert.equal(a.groups.length, expected.groups.size, label);
    const seen = new Set();
    for (const group of a.groups) {
      assert(expected.groups.has(group.key) && !seen.has(group.key), `${label} group ${group.key}`);
      seen.add(group.key);
      assertWorlds(group.worlds, expected.groups.get(group.key), label);
    }
    if (minDistance >= 2) {
      assert.equal(a.witness, null, label);
    } else {
      assert(a.witness, `${label} missing ambiguity witness`);
      const first = byID.get(worldKey(a.witness.a));
      const second = byID.get(worldKey(a.witness.b));
      assert(first && second && first !== second, `${label} witness identities`);
      assertWorlds([a.witness.a, a.witness.b], [first, second], label);
      const rows = differingRows(first, second);
      assert.equal(rows.length, minDistance, `${label} witness must attain minimum distance`);
      assert.deepEqual(a.witness.diffRows, rows, `${label} witness rows`);
    }
  }
  const entries = checkExport(plan, grid, minDistance, observations, label);
  return { minDistance, rowPairs, entries };
}

function expectedExchange(grid, row, i, j) {
  return grid.map((line, r) => line.map((value, k) => {
    if (r !== row) return value;
    if (k === i) return line[j];
    if (k === j) return line[i];
    return value;
  }));
}

function checkRepairs(plan) {
  let grid = plan.initial;
  let count = 0;
  for (const [row, target] of plan.good.entries()) {
    for (let i = 0; i < target.length; i++) {
      if (grid[row][i] === target[i]) continue;
      const j = grid[row].findIndex((v, k) => k > i && v === target[i] && v !== target[k]);
      assert(j > i, `${plan.id} template row cannot be restored by exchanges`);
      grid = Protocol.exchange(freezeGrid(grid), row, i, j);
      count++;
    }
  }
  assert.deepEqual(grid, plan.good, `${plan.id} repaired grid`);
  return count;
}

assert.deepEqual(PLANS.map((p) => p.n).sort((a, b) => a - b), [3, 6, 12]);
assert.equal(new Set(PLANS.map((p) => p.id)).size, PLANS.length);
for (const plan of PLANS) {
  const started = performance.now();
  const template = verifyGrid(plan, plan.good, `${plan.id} good`);
  const broken = verifyGrid(plan, plan.initial, `${plan.id} initial`);
  assert(template.minDistance >= 2 && broken.minDistance < 2, `${plan.id} template difficulty`);
  assert.deepEqual(Protocol.analyze(plan.good), Protocol.analyze(plan.good, -1));
  const repairs = checkRepairs(plan);
  let exchanges = 0;
  let decoderEntries = template.entries + broken.entries;
  for (const [name, grid] of [["good", plan.good], ["initial", plan.initial]]) {
    for (const [row, line] of grid.entries()) {
      for (let i = 0; i < line.length; i++) {
        for (let j = i + 1; j < line.length; j++) {
          const label = `${plan.id}/${name} row ${row} swap ${i},${j}`;
          const next = Protocol.exchange(grid, row, i, j);
          assert.deepEqual(next, expectedExchange(grid, row, i, j), `${label} exchange`);
          if (line[i] === line[j]) continue; // Same placement leaves a previously tested grid.
          assert.deepEqual(Protocol.exchange(freezeGrid(next), row, j, i), grid, `${label} inverse`);
          decoderEntries += verifyGrid(plan, next, label).entries;
          exchanges++;
        }
      }
    }
  }
  console.log(
    `${plan.id}: ${2 * plan.n} secrets, ${plan.good.length} rows, template/broken distance ` +
    `${template.minDistance}/${broken.minDistance}, broken pairs by erased row ${broken.rowPairs.join("/")}, ` +
    `${repairs} restoring exchanges, ${exchanges} placement-changing exchanges, ${decoderEntries} decoder entries, ` +
    `${(performance.now() - started).toFixed(1)} ms`
  );
}

// These balanced grids also exercise an empty observed word, opposite defects
// in the same group, indistinguishable columns and groups of more than two.
for (const grid of [
  [[0, 0, 0]],
  [[1, 1, -1, -1, 0, 0], [1, 1, -1, -1, 0, 0]],
]) {
  const plan = { id: "degenerate", n: grid[0].length, title: "Degenerate", en: "Degenerate" };
  verifyGrid(plan, grid, plan.id);
}
console.log("Degenerate grids: all-shelf row and repeated columns verified.");
