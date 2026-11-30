const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const engine = require("../engine.js");

const yard = (head, ...sidings) => ({ head, sidings });
const move = (track, dir, n) => ({ track, dir, n });

// This oracle stores cars in physical left-to-right order throughout the yard.
// A block therefore crosses the turnout by concatenation, with no reversal.
function shortestDistance(state, target) {
  const first = [
    state.head.slice().reverse().join(""),
    ...state.sidings.map(row => row.join("")),
  ];
  const manifest = target.join("");
  let frontier = [first];
  const seen = new Set([first.join("|")]);
  const capacities = [3, 5, 3, 3];
  for (let depth = 0; frontier.length; depth++) {
    const next = [];
    for (const tracks of frontier) {
      if (tracks[0] === "" && tracks[1] === manifest) return depth;
      function visit(track, head, siding) {
        const neighbor = tracks.slice();
        neighbor[0] = head;
        neighbor[track] = siding;
        const key = neighbor.join("|");
        if (!seen.has(key)) {
          seen.add(key);
          next.push(neighbor);
        }
      }
      const head = tracks[0];
      for (let track = 1; track <= 3; track++) {
        const siding = tracks[track];
        const pullLimit = Math.min(siding.length, 3 - head.length);
        for (let n = 1; n <= pullLimit; n++) {
          visit(track, head + siding.slice(0, n), siding.slice(n));
        }
        const pushLimit = Math.min(head.length, capacities[track] - siding.length);
        for (let n = 1; n <= pushLimit; n++) {
          visit(track, head.slice(0, -n), head.slice(-n) + siding);
        }
      }
    }
    frontier = next;
  }
  return null;
}

test("the browser classic script exposes the rules without a module loader", () => {
  const browser = {};
  browser.window = browser;
  vm.runInNewContext(fs.readFileSync(require.resolve("../engine.js"), "utf8"), browser);
  assert.equal(typeof browser.window.RailEngine.apply, "function");
});

test("pulling or pushing reverses a cut onto the new near end", () => {
  const start = yard([5], [0, 1, 2], [3], [4]);
  const saved = JSON.stringify(start);
  const pulled = engine.apply(start, move(0, "pull", 2));
  assert.deepEqual(pulled, yard([1, 0, 5], [2], [3], [4]));
  assert.deepEqual(engine.apply(pulled, move(0, "push", 2)), start);
  assert.deepEqual(engine.apply(pulled, move(1, "push", 2)), yard([5], [2], [0, 1, 3], [4]));
  assert.equal(JSON.stringify(start), saved);
});

test("move enumeration and application enforce source size and both destination capacities", () => {
  const base = yard([0, 1], [2], [3, 4, 5], []);
  const legal = [
    move(0, "pull", 1), move(0, "push", 1), move(0, "push", 2),
    move(1, "pull", 1), move(2, "push", 1), move(2, "push", 2),
  ];
  const signature = ({ track, dir, n }) => [track, dir, n].join("/");
  assert.deepEqual(engine.moves(base).map(signature).sort(), legal.map(signature).sort());
  for (let t = 0; t < 3; t++) {
    for (const dir of ["pull", "push"]) {
      for (let n = 1; n <= 3; n++) {
        const candidate = move(t, dir, n);
        assert.equal(Boolean(engine.apply(base, candidate)), legal.some(m => signature(m) === signature(candidate)));
      }
    }
  }
  const departureFull = yard([5], [0, 1, 2, 3, 4], [], []);
  assert.equal(engine.apply(departureFull, move(0, "push", 1)), null);
  for (const invalid of [move(0, "push", 0), move(1, "push", 4), move(0, "pull", 0.5),
    move(3, "pull", 1), move(-1, "push", 1), move(0, "left", 1)]) {
    assert.equal(engine.apply(base, invalid), null);
  }
});

test("saved states must have all six distinct integer car IDs and respect track limits", () => {
  assert.equal(engine.validState(yard([], [0, 1, 2], [3, 4], [5])), true);
  const invalid = [
    null, {}, yard([], [0, 1], [3, 4, 5]), yard([], [0, 1], [3], [4], [2, 5]),
    yard([0, 1, 2, 3], [4], [5], []), yard([], [0, 1, 2, 3, 4, 5], [], []),
    yard([], [0], [1, 2, 3, 4], [5]), yard([], [0], [1], [2, 3, 4, 5]),
    yard([], [0, 1, 2], [3], [4]), yard([], [0, 1, 2], [3, 4], [4]),
    yard([], [0, 1, 2], [3, 4], [6]), yard([], [0, 1, 2], [3, 4], ["5"]),
    yard([], [0, 1, 2], [3, 4], [5.5]), yard([], [0, 1, 2], [3, 4], "5"),
  ];
  for (const state of invalid) assert.equal(engine.validState(state), false, JSON.stringify(state));
});

test("dispatch requires an empty head and the exact ordered manifest", () => {
  const goal = [2, 3, 0];
  const done = yard([], [2, 3, 0], [1, 4], [5]);
  assert.equal(engine.solved(done, goal), true);
  assert.deepEqual(engine.solve(done, goal), []);
  assert.equal(engine.hint(done, goal), null);
  assert.equal(engine.solved(yard([1], [2, 3, 0], [4], [5]), goal), false);
  assert.equal(engine.solved(yard([], [2, 3, 0, 1], [4], [5]), goal), false);
  assert.equal(engine.solved(yard([], [0, 3, 2], [1, 4], [5]), goal), false);
});

test("hints recover optimally from a mid-shift state with a partly loaded head", () => {
  const target = [4, 2, 1, 0];
  let state = yard([3, 5], [0, 1], [2], [4]);
  const distance = shortestDistance(state, target);
  assert.ok(distance > 0);
  for (let remaining = distance; remaining > 0; remaining--) {
    const action = engine.hint(state, target);
    assert.ok(action);
    state = engine.apply(state, action);
    assert.ok(engine.validState(state));
  }
  assert.deepEqual(state.head, []);
  assert.deepEqual(state.sidings[0], target);
});

function checkSolution(level) {
  assert.equal(engine.validState(level.initial), true, level.title);
  assert.ok([3, 4].includes(level.target.length));
  assert.equal(new Set(level.target).size, level.target.length);
  const route = engine.solve(level.initial, level.target);
  assert.ok(Array.isArray(route) && route.length > 0, level.title);
  assert.equal(route.length, level.par, level.title);
  const end = route.reduce((state, action) => {
    const next = engine.apply(state, action);
    assert.ok(engine.validState(next), level.title);
    return next;
  }, level.initial);
  assert.deepEqual(end.head, []);
  assert.deepEqual(end.sidings[0], level.target);
  const hint = engine.hint(level.initial, level.target);
  const afterHint = engine.apply(level.initial, hint);
  assert.ok(afterHint);
  assert.equal(engine.solve(afterHint, level.target).length, level.par - 1);
}

test("each campaign job can be dispatched in its advertised minimum number of moves", () => {
  assert.ok(engine.levels.length >= 6);
  assert.equal(new Set(engine.levels.map(level => level.id)).size, engine.levels.length);
  assert.equal(new Set(engine.levels.map(level => JSON.stringify([level.initial, level.target]))).size, engine.levels.length);
  for (const level of engine.levels) {
    checkSolution(level);
    assert.equal(level.par, shortestDistance(level.initial, level.target), level.title);
  }
  assert.ok(engine.levels[0].par < engine.levels.at(-1).par);
});

test("daily jobs repeat for the same calendar date and supply varied reachable challenges", () => {
  const dates = ["2024-02-29", "2026-11-30", "2026-12-01", "2026-12-02", "2027-01-01"];
  const puzzles = new Set();
  for (const date of dates) {
    const level = engine.daily(date);
    assert.deepEqual(engine.daily(date), level);
    checkSolution(level);
    puzzles.add(JSON.stringify([level.initial, level.target]));
  }
  assert.ok(puzzles.size > 1);
});
