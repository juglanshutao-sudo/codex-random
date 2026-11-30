"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { trace, findHint } = require("../engine.js");

const board = (...tiles) => ({ width: 8, height: 5, tiles });
const source = (x, y, dir, color = "amber") => ({ x, y, dir, color, type: "source" });
const receiver = (x, y, color = "amber") => ({ x, y, color, type: "receiver" });
const mirror = (x, y, orientation, fixed = false) => ({ x, y, orientation, fixed, type: "mirror" });
const splitter = (x, y, orientation) => ({ x, y, orientation, type: "splitter" });

test("both mirror faces obey reflection from all four sides", () => {
  const incident = {
    N: [3, 3], E: [2, 2], S: [3, 1], W: [4, 2],
  };
  const next = {
    N: [3, 1], E: [4, 2], S: [3, 3], W: [2, 2],
  };
  const outgoing = [
    { N: "E", E: "N", S: "W", W: "S" },
    { N: "W", E: "S", S: "E", W: "N" },
  ];
  for (const [orientation, directions] of outgoing.entries()) {
    for (const [incoming, reflected] of Object.entries(directions)) {
      const level = board(source(...incident[incoming], incoming), mirror(3, 2, orientation), receiver(...next[reflected]));
      assert.deepEqual(trace(level).lit, [2], `orientation ${orientation} from ${incoming}`);
    }
  }
});

test("escaping rays stop at the outer edge, halfway beyond the cell center", () => {
  const level = board(source(0, 3, "W"));
  assert.deepEqual(trace(level).segments, [
    { x1: 0, y1: 3, x2: -0.5, y2: 3, color: "amber" },
  ]);
  assert.equal(trace(level).solved, false);
});

test("a filter changes only the outgoing segment and a receiver absorbs the ray", () => {
  const level = board(source(1, 2, "E"), { x: 2, y: 2, type: "filter", color: "cyan" }, receiver(4, 2, "cyan"), receiver(5, 2, "cyan"));
  const result = trace(level);
  assert.deepEqual(result.segments.map(s => s.color), ["amber", "cyan", "cyan"]);
  assert.deepEqual(result.lit, [2]);
  assert.equal(result.solved, false);
  level.tiles[2].color = "rose";
  assert.deepEqual(trace(level).lit, []);
});

test("blocks and other emitters absorb incoming light", () => {
  for (const obstacle of [{ x: 2, y: 2, type: "block" }, source(2, 2, "N")]) {
    assert.deepEqual(trace(board(source(0, 2, "E"), obstacle, receiver(4, 2))).lit, []);
  }
});

test("a splitter sends one ray straight and one reflected to their respective receivers", () => {
  const level = board(source(0, 2, "E"), splitter(2, 2, 1), receiver(6, 2), receiver(2, 0));
  assert.deepEqual(trace(level).lit, [2]);
  assert.deepEqual(trace(level, { 1: 0 }).lit, [2, 3]);
  assert.equal(trace(level, { 1: 0 }).solved, true);
});

test("a splitter can close a circulating path without dropping the exiting ray", () => {
  const level = board(source(0, 1, "E"), splitter(2, 1, 0), mirror(5, 1, 1), mirror(5, 3, 0), mirror(2, 3, 1), receiver(2, 0));
  const result = trace(level);
  const continuesAcrossTop = result.segments.filter(s => s.x1 === 2 && s.y1 === 1 && s.x2 === 3 && s.y2 === 1);
  assert.equal(continuesAcrossTop.length, 1);
  assert.ok(result.segments.some(s => s.x1 === 2 && s.y1 === 2 && s.y2 === 1));
  assert.deepEqual(result.lit, [5]);
  assert.equal(result.solved, true);
});

test("rays on a shared path keep distinct colors", () => {
  const level = board(source(0, 2, "E", "rose"), source(2, 0, "S"), splitter(2, 2, 1), receiver(5, 2, "rose"));
  for (const color of ["rose", "amber"]) {
    level.tiles[3].color = color;
    assert.deepEqual(trace(level).lit, [3]);
  }
});

test("absolute rotations preserve defaults, fixed mirrors, and the caller's state", () => {
  const fixedMirror = Object.freeze(mirror(3, 2, 0, true));
  const level = board(source(0, 2, "E"), fixedMirror, receiver(3, 0));
  const rotations = Object.freeze({ 1: 1 });
  assert.equal(trace(level, rotations).solved, true);
  level.tiles[1] = mirror(3, 2, 1);
  assert.equal(trace(level).solved, false);
  assert.equal(trace(level, { 1: 0 }).solved, true);
  assert.equal(level.tiles[1].orientation, 1);
});

test("hints use the current configuration and choose a shortest solution", () => {
  const level = board(source(0, 1, "E"), mirror(2, 1, 1), mirror(2, 3, 1), receiver(5, 3), mirror(6, 4, 1));
  assert.equal(findHint(level), null);
  assert.equal(findHint(level, { 1: 0, 4: 0 }), 1);
  const rotations = { 1: 0, 2: 0 };
  const first = findHint(level, rotations);
  assert.ok([1, 2].includes(first));
  assert.deepEqual(rotations, { 1: 0, 2: 0 });
  rotations[first] = 1;
  assert.equal(findHint(level, rotations), first === 1 ? 2 : 1);
});

test("unsolvable boards return no hint and never recommend a fixed piece", () => {
  const level = board(source(0, 2, "E"), mirror(3, 2, 1, true), receiver(3, 0), mirror(7, 4, 0));
  assert.equal(findHint(level), null);
});
