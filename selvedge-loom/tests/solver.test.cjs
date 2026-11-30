const test = require("node:test");
const assert = require("node:assert/strict");
const Loom = require("../loom.js");
const InverseLoom = require("../solver.js");

test("identical lift signatures share exactly one shaft or treadle in first-appearance order", () => {
  const matrix = [
    [true, false, true, true, false],
    [false, true, false, true, true],
    [true, false, true, true, false]
  ];
  assert.deepEqual(InverseLoom.analyze(matrix), {
    shafts: 3, treadles: 2, warpGroups: [[0, 2], [1, 4], [3]],
    pickGroups: [[0, 2], [1]], feasible: true
  });
  const options = {
    name: "三综实验",
    warpColors: ["#111111", "#223344", "#abcdef", "#ffffff", "#556677"],
    weftColors: ["#ffff00", "#117744", "#665511"]
  };
  const draft = InverseLoom.synthesize(matrix, options);
  assert.equal(draft.name, options.name);
  assert.deepEqual(draft.warpColors, options.warpColors);
  assert.deepEqual(draft.weftColors, options.weftColors);
  assert.notEqual(draft.warpColors, options.warpColors);
  assert.deepEqual(draft.threading, [0, 1, 0, 2, 1]);
  assert.deepEqual(draft.treadling, [0, 1, 0]);
  assert.deepEqual(InverseLoom.fromDraft(draft), matrix);
});

test("five-end satin is impossible on four shafts with one treadle per pick", () => {
  const satin = Array.from({length: 5}, (_, y) =>
    Array.from({length: 5}, (_, x) => x !== (y * 2) % 5));
  const a = InverseLoom.analyze(satin);
  assert.equal(a.shafts, 5);
  assert.equal(a.treadles, 5);
  assert.equal(a.feasible, false);
  assert.throws(() => InverseLoom.synthesize(satin), /5.*5/);
});

test("one axis alone can exceed the loom limit", () => {
  const matrix = [
    [false, false, false, false, true],
    [false, false, true, true, false],
    [false, true, false, true, false]
  ];
  const a = InverseLoom.analyze(matrix);
  assert.equal(a.shafts, 5);
  assert.equal(a.treadles, 3);
  assert.equal(a.feasible, false);
  assert.throws(() => InverseLoom.synthesize(matrix), /5.*3/);
});

test("both uniform structures use a single shaft and treadle even at the full repeat limit", () => {
  for (const up of [true, false]) {
    const matrix = Array.from({length: 24}, () => Array(24).fill(up));
    const draft = InverseLoom.synthesize(matrix);
    assert.equal(InverseLoom.analyze(matrix).shafts, 1);
    assert.equal(InverseLoom.analyze(matrix).treadles, 1);
    assert.equal(Loom.validateDraft(draft), true);
    assert.deepEqual(InverseLoom.fromDraft(draft), matrix);
  }
});

test("invalid palette falls back on its own axis, and groups need no yarn information", () => {
  const matrix = [[false, true], [true, true]];
  const weft = ["#fF5533", "#12345a"];
  for (const warp of [["#000000"], ["#123456", "#qwerty"], Array(2)]) {
    const draft = InverseLoom.synthesize(matrix, { warpColors: warp, weftColors: weft });
    assert.deepEqual(draft.warpColors, ["#243149", "#243149"]);
    assert.deepEqual(draft.weftColors, weft);
  }
  assert.equal(InverseLoom.synthesize([[true]], {name: " "}).weftColors[0], "#e9d9b6");
});

test("holes, non-booleans, ragged rows and excessive counts cannot be mistaken for a draft", () => {
  const bad = [null, [], [[]], [Array(1)], Array(2), [[1]], [[true], [true, false]],
    Array(25).fill([false]), [Array(25).fill(false)], [[true, undefined]]];
  for (const input of bad) {
    assert.throws(() => InverseLoom.analyze(input));
    assert.throws(() => InverseLoom.synthesize(input));
  }
});

test("deterministic randomized loom drafts reconstruct every crossing for 1–4 independently used shafts and treadles", () => {
  let state = 12345;
  function draw(upper) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * upper);
  }
  for (let shafts = 1; shafts <= 4; shafts++) {
    for (let treadles = 1; treadles <= 4; treadles++) {
      for (let trial = 0; trial < 16; trial++) {
        const width = shafts + draw(25 - shafts);
        const height = treadles + draw(25 - treadles);
        const threading = Array.from({length: width}, (_, i) => i < shafts ? i : draw(shafts));
        const treadling = Array.from({length: height}, (_, i) => i < treadles ? i : draw(treadles));
        const tieUp = Array.from({length: 4}, () => Array.from({length: 4}, () => !!draw(2)));
        const draft = {name: "回织", threading, treadling, tieUp,
          warpColors: Array(width).fill("#888888"), weftColors: Array(height).fill("#ffeedd")};
        const matrix = treadling.map(t => threading.map(s => tieUp[t][s]));
        assert.deepEqual(InverseLoom.fromDraft(draft), matrix);
        const result = InverseLoom.synthesize(matrix);
        assert.ok(Loom.validateDraft(result));
        for (let y = 0; y < height; y++) {
          for (let x = 0; x < width; x++) assert.equal(Loom.warpOnTop(result, x, y), matrix[y][x]);
        }
        assert.ok(InverseLoom.analyze(matrix).shafts <= shafts);
        assert.ok(InverseLoom.analyze(matrix).treadles <= treadles);
      }
    }
  }
});
