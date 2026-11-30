const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const engine = require("../engine.js");

test("the standalone browser script exposes the puzzle engine without a loader", () => {
  const browser = { window: {} };
  const source = fs.readFileSync(path.join(__dirname, "../engine.js"), "utf8");
  vm.runInNewContext(source, browser);
  assert.equal(typeof browser.window.YardEngine?.getCampaigns, "function");
});

test("a cut moves from switch end to switch end without reversal or mutation", () => {
  const tracks = [[1, 2, 3, 4], [5], [6]];
  const result = engine.applyMove(tracks, [5, 3, 3], { from: 0, to: 1, count: 2 });
  assert.deepEqual(result, [[3, 4], [1, 2, 5], [6]]);
  assert.deepEqual(tracks, [[1, 2, 3, 4], [5], [6]]);
});

test("legal moves enforce the shunter limit, available stock and siding capacity", () => {
  const tracks = [[1, 2, 3, 4], [], [5]];
  const capacities = [4, 4, 1];
  const legal = engine.legalMoves(tracks, capacities);
  assert.deepEqual(legal.map(m => [m.from, m.to, m.count]).sort(), [
    [0, 1, 1], [0, 1, 2], [0, 1, 3], [2, 1, 1],
  ]);
  for (const move of [
    null, { from: 0, to: 0, count: 1 }, { from: 2, to: 1, count: 2 },
    { from: 1, to: 2, count: 1 }, { from: 0, to: 1, count: 4 },
    { from: 0, to: 2, count: 1 }, { from: 0, to: 1, count: 0 },
    { from: 0, to: 1, count: 1.5 }, { from: -1, to: 1, count: 1 },
    { from: 0, to: 3, count: 1 }, { from: "0", to: 1, count: 1 },
  ]) {
    assert.equal(engine.applyMove(tracks, capacities, move), null);
  }
});

test("dispatch requires the full ordered prefix on the departure track", () => {
  const goal = [1, 2, 3];
  assert.equal(engine.isSolved([[1, 2, 3, 4], [], []], goal), true);
  assert.equal(engine.isSolved([[4, 1, 2, 3], [], []], goal), false);
  assert.equal(engine.isSolved([[1, 2], [3], []], goal), false);
  assert.equal(engine.isSolved([[2, 1, 3], [], []], goal), false);
  assert.equal(engine.isSolved([[], [1, 2, 3], []], goal), false);
});

test("shortest hints combine cars and distinguish solved and unreachable yards", () => {
  const capacities = [5, 3, 3];
  const start = [[3, 4], [1, 2], [5, 6]];
  assert.deepEqual(engine.solve(start, capacities, [5, 1, 2]), [
    { from: 1, to: 0, count: 2 }, { from: 2, to: 0, count: 1 },
  ]);
  assert.deepEqual(engine.solve(start, capacities, [3, 4]), []);
  assert.equal(engine.solve([[1], [2], [3]], [1, 1, 1], [2]), null);
  assert.equal(engine.solve(start, capacities, [7]), null);
});

function checkPuzzle(puzzle) {
  assert.equal(puzzle.tracks.length, 3);
  assert.equal(puzzle.capacities.length, 3);
  assert.ok(puzzle.goal.length >= 3 && puzzle.goal.length <= 5);
  const wagons = puzzle.tracks.flat();
  assert.equal(new Set(wagons).size, wagons.length);
  assert.ok(puzzle.goal.every(wagon => wagons.includes(wagon)));
  assert.ok(puzzle.tracks.every((track, index) => track.length <= puzzle.capacities[index]));
  const route = engine.solve(puzzle.tracks, puzzle.capacities, puzzle.goal);
  assert.ok(route && route.length > 0);
  assert.equal(route.length, puzzle.par);
  let yard = puzzle.tracks;
  for (const move of route) {
    yard = engine.applyMove(yard, puzzle.capacities, move);
    assert.ok(yard);
  }
  assert.deepEqual(yard[0].slice(0, puzzle.goal.length), puzzle.goal);
}

test("campaigns progress from a short first dispatch to harder solved-by-search puzzles", () => {
  const campaigns = engine.getCampaigns();
  assert.ok([5, 6].includes(campaigns.length));
  assert.equal(new Set(campaigns.map(p => p.id)).size, campaigns.length);
  assert.ok(campaigns[0].par <= 3);
  assert.ok(campaigns.at(-1).par >= 6);
  assert.equal(campaigns[0].goal.length, 3);
  assert.equal(campaigns.at(-1).goal.length, 5);
  campaigns.forEach(checkPuzzle);
  const pars = campaigns.map(p => p.par);
  assert.deepEqual(pars, [...pars].sort((a, b) => a - b));
  campaigns[0].tracks[0].push(99);
  assert.ok(!engine.getCampaigns()[0].tracks.flat().includes(99));
});

test("a date fixes a reproducible daily dispatch, while the week varies", () => {
  const layouts = new Set();
  for (const day of ["01", "02", "03", "04", "05", "06", "07"]) {
    const date = "2026-12-" + day;
    const puzzle = engine.getDaily(date);
    assert.deepEqual(puzzle, engine.getDaily(date));
    assert.ok(puzzle.id.includes(date));
    checkPuzzle(puzzle);
    layouts.add(JSON.stringify([puzzle.tracks, puzzle.goal]));
  }
  assert.equal(layouts.size, 7);
});
