const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const vm = require("node:vm");
const engine = require("../engine.js");

const names = ["鸥尾邮局", "盐灯屿", "蓝布湾", "钟匠岛", "苔顶灯塔", "鲸骨港", "白帆岬"];
const samples = ["FOG-017", "泉州", "017", ...Array.from({ length: 64 }, (_, i) => `voyage-${i}`)];

// This reference search builds its own transitions from the published chart.
// Track whether a route waited so equal-length alternatives can be distinguished.
function referenceSearch(board, state) {
  let frontier = [{ ...state, waited: false }];
  const seen = new Set();
  for (let distance = 0; frontier.length; distance++) {
    const complete = frontier.filter((s) => s.delivered === 3);
    if (complete.length) {
      return { distance, anyWait: complete.some((s) => s.waited) };
    }
    const next = [];
    for (const s of frontier) {
      const destinations = [s.at];
      for (const { a, b, mask } of board.edges) {
        if ((mask & (1 << s.phase)) === 0) continue;
        if (a === s.at) destinations.push(b);
        if (b === s.at) destinations.push(a);
      }
      for (const at of destinations) {
        const target = board.targets.indexOf(at);
        const delivered = target === -1 ? s.delivered : s.delivered | (1 << target);
        const phase = (s.phase + 1) % 4;
        const waited = s.waited || at === s.at;
        const key = [at, phase, delivered, waited].join(",");
        if (seen.has(key)) continue;
        seen.add(key);
        next.push({ at, phase, delivered, waited });
      }
    }
    frontier = next;
  }
  throw new Error("No reachable delivery route");
}

function orientation(a, b, c) {
  return Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));
}

function intersects(a, b, c, d) {
  function contains(p, q, r) {
    return Math.min(p.x, q.x) <= r.x && r.x <= Math.max(p.x, q.x) &&
      Math.min(p.y, q.y) <= r.y && r.y <= Math.max(p.y, q.y);
  }
  const abc = orientation(a, b, c);
  const abd = orientation(a, b, d);
  const cda = orientation(c, d, a);
  const cdb = orientation(c, d, b);
  if (!abc && contains(a, b, c)) return true;
  if (!abd && contains(a, b, d)) return true;
  if (!cda && contains(c, d, a)) return true;
  if (!cdb && contains(c, d, b)) return true;
  return abc * abd < 0 && cda * cdb < 0;
}

test("charts are reproducible, distinct, connected, and planar", () => {
  const puzzles = new Set();
  for (const seed of samples) {
    const board = engine.generate(seed);
    assert.deepEqual(board, engine.generate(seed), seed);
    assert.equal(board.seed, seed);
    assert.equal(board.start, 0);
    assert.deepEqual(board.ports.map((port) => port.name), names);
    assert.deepEqual(board.ports.map((port) => port.id), [0, 1, 2, 3, 4, 5, 6]);
    assert.ok(board.ports.every(({ x, y }) => x > 0 && x < 760 && y > 0 && y < 460));
    assert.ok(Number.isInteger(board.phase) && board.phase >= 0 && board.phase < 4);
    assert.equal(board.targets.length, 2);
    assert.equal(new Set(board.targets).size, 2);
    assert.ok(board.targets.every((id) => Number.isInteger(id) && id > 0 && id < 7));
    const pairs = new Set();
    for (const [index, edge] of board.edges.entries()) {
      const { a, b, mask } = edge;
      assert.ok([a, b].every((id) => Number.isInteger(id) && id >= 0 && id < 7));
      assert.notEqual(a, b);
      assert.ok(Number.isInteger(mask) && mask >= 1 && mask <= 15);
      const pair = [Math.min(a, b), Math.max(a, b)].join(",");
      assert.ok(!pairs.has(pair), `duplicate edge ${pair}`);
      pairs.add(pair);
      for (const other of board.edges.slice(index + 1)) {
        if ([other.a, other.b].some((id) => id === a || id === b)) continue;
        assert.ok(!intersects(board.ports[a], board.ports[b], board.ports[other.a],
          board.ports[other.b]), `crossing edges on ${seed}`);
      }
    }
    const connected = new Set([board.start]);
    for (let pass = 0; pass < board.ports.length; pass++) {
      for (const { a, b } of board.edges) {
        if (connected.has(a)) connected.add(b);
        if (connected.has(b)) connected.add(a);
      }
    }
    assert.equal(connected.size, 7);
    puzzles.add(JSON.stringify([board.edges, board.phase, board.targets]));
  }
  assert.ok(puzzles.size > samples.length / 2);
});

test("par and route hints agree with independent optima, including midway states", () => {
  for (const seed of samples) {
    const board = engine.generate(seed);
    const start = engine.initial(board);
    assert.deepEqual(start, { at: 0, phase: board.phase, delivered: 0, turns: 0 });
    const reference = referenceSearch(board, start);
    assert.equal(board.par, reference.distance, seed);
    const midway = engine.step(board, start, start.at);
    for (const state of [start, midway]) {
      const path = engine.solve(board, state);
      const expected = state === start ? reference.distance : referenceSearch(board, state).distance;
      assert.equal(path.length, expected, seed);
      let current = state;
      for (const destination of path) {
        assert.ok(engine.options(board, current).includes(destination), seed);
        current = engine.step(board, current, destination);
      }
      assert.equal(current.delivered, 3, seed);
      assert.equal(current.turns, state.turns + expected);
      assert.deepEqual(engine.solve(board, current), []);
      assert.deepEqual(engine.options(board, current), []);
    }
  }
});

test("the opening has an immediate sailing option and a shortest route with a wait", () => {
  const board = engine.generate("FOG-017");
  const state = engine.initial(board);
  assert.ok(engine.options(board, state).some((id) => id !== state.at));
  assert.ok(referenceSearch(board, state).anyWait);
});

test("available moves and their results match the tide masks throughout each chart", () => {
  for (const seed of samples.slice(0, 12)) {
    const board = engine.generate(seed);
    for (const port of board.ports) {
      for (let phase = 0; phase < 4; phase++) {
        const ownTarget = board.targets.indexOf(port.id);
        const delivered = ownTarget === -1 ? 0 : 1 << ownTarget;
        const state = Object.freeze({ at: port.id, phase, delivered, turns: 8 });
        const actual = [...engine.options(board, state)].sort((a, b) => a - b);
        const expected = board.ports.map((p) => p.id).filter((to) => {
          return to === port.id || board.edges.some(({ a, b, mask }) => {
            return (mask & (1 << phase)) && ((a === port.id && b === to) || (a === to && b === port.id));
          });
        });
        assert.deepEqual(actual, expected);
        for (const to of expected) {
          const arrivalTarget = board.targets.indexOf(to);
          const arrivalMask = arrivalTarget === -1 ? 0 : 1 << arrivalTarget;
          assert.deepEqual(engine.step(board, state, to), {
            at: to, phase: (phase + 1) % 4, delivered: delivered | arrivalMask, turns: 9
          });
        }
      }
    }
  }
});

test("sailing checks the departure phase in both directions and both actions cost a tick", () => {
  const board = {
    ...engine.generate("rule-check"),
    start: 0,
    phase: 3,
    targets: [2, 1],
    edges: [
      { a: 1, b: 0, mask: 1 << 3 },
      { a: 1, b: 2, mask: 1 << 1 },
      { a: 2, b: 3, mask: 15 },
      { a: 3, b: 4, mask: 15 },
      { a: 4, b: 5, mask: 15 },
      { a: 5, b: 6, mask: 15 }
    ]
  };
  const start = Object.freeze(engine.initial(board));
  assert.deepEqual([...engine.options(board, start)].sort(), [0, 1]);
  assert.throws(() => engine.step(board, start, 2));
  const first = Object.freeze(engine.step(board, start, 1));
  assert.deepEqual(first, { at: 1, phase: 0, delivered: 2, turns: 1 });
  assert.deepEqual(engine.options(board, first), [1]);
  assert.throws(() => engine.step(board, first, 0));
  const waiting = Object.freeze(engine.step(board, first, 1));
  assert.deepEqual(waiting, { at: 1, phase: 1, delivered: 2, turns: 2 });
  const last = Object.freeze(engine.step(board, waiting, 2));
  assert.deepEqual(last, { at: 2, phase: 2, delivered: 3, turns: 3 });
  assert.deepEqual(engine.options(board, last), []);
  assert.deepEqual(engine.solve(board, last), []);
  assert.throws(() => engine.step(board, last, 2));
  assert.deepEqual(start, { at: 0, phase: 3, delivered: 0, turns: 0 });
});

test("classic scripts expose the same engine in an offline browser context", () => {
  const context = vm.createContext({});
  vm.runInContext(readFileSync(require.resolve("../engine.js"), "utf8"), context);
  for (const method of ["generate", "initial", "options", "step", "solve"]) {
    assert.equal(typeof context.TideEngine[method], "function");
  }
  const seed = "FOG-017";
  assert.equal(JSON.stringify(context.TideEngine.generate(seed)), JSON.stringify(engine.generate(seed)));
});
