const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const filename = path.join(__dirname, "..", "loom.js");
const Loom = require(filename);

function draft() {
  return {
    name: "布样",
    warp: "#263f69",
    weft: "#EEE0BF",
    threading: [0, 1],
    treadling: [0, 1],
    tieup: [
      [true, false, true, false],
      [false, true, false, true],
      [true, false, true, false],
      [false, true, false, true]
    ]
  };
}

test("classic script loads without CommonJS or a network", () => {
  const browser = {};
  vm.runInNewContext(fs.readFileSync(filename, "utf8"), browser);
  assert.equal(browser.Loom.presets.length, 6);
  assert.equal(browser.Loom.validate(draft()), true);
});

test("six distinct bound cloth samples and the default indigo chevron", () => {
  assert.ok(Array.isArray(Loom.presets));
  assert.equal(Loom.presets.length, 6);
  const first = Loom.presets[0];
  assert.equal(first.english, "Chevron Twill");
  assert.equal(first.draft.name, "山形斜纹");
  assert.equal(first.draft.warp, "#263f69");
  assert.equal(first.draft.weft, "#eee0bf");
  const ids = new Set();
  const drawdowns = new Set();
  for (const { id, draft } of Loom.presets) {
    ids.add(id);
    assert.ok(Loom.validate(draft), id);
    const stats = Loom.analyze(draft);
    assert.ok(Number.isFinite(stats.warpFloat) && Number.isFinite(stats.weftFloat), id);
    drawdowns.add(Array.from({ length: 144 }, (_, i) =>
      Number(Loom.warpOnTop(draft, i % 12, Math.floor(i / 12)))).join(""));
  }
  assert.equal(ids.size, 6);
  assert.equal(drawdowns.size, 6);
});

test("drawdown follows the treadle row and shaft column and repeats in both axes", () => {
  const example = draft();
  example.threading = [2, 0, 1];
  example.treadling = [1, 0];
  example.tieup[0] = [true, false, false, true];
  example.tieup[1] = [false, true, false, false];
  assert.equal(Loom.warpOnTop(example, 2, 0), true);
  assert.equal(Loom.warpOnTop(example, 1, 0), false);
  assert.equal(Loom.warpOnTop(example, 4, 3), true);
  assert.equal(Loom.warpOnTop(example, -2, -1), true);
});

test("validation accepts the minimum and maximum repeat lengths and Unicode names", () => {
  const example = draft();
  example.threading = [0];
  example.treadling = Array(64).fill(3);
  example.name = "🧶".repeat(40);
  assert.equal(Loom.validate(example), true);
});

test("validation rejects invalid document shape, control characters, colors, and incomplete repeats", () => {
  const example = draft();
  const badRow = [true, false, 1, false];
  const missingKey = draft();
  delete missingKey.warp;
  for (const invalid of [
    null, false, [], {}, missingKey, { ...example, revision: 1 },
    { ...example, name: "  " }, { ...example, name: "布\n样" },
    { ...example, name: "\u202e隐藏" }, { ...example, name: "长".repeat(41) },
    { ...example, warp: "#234" }, { ...example, weft: "#aabbcz" },
    { ...example, threading: [] }, { ...example, treadling: Array(65).fill(1) },
    { ...example, threading: [0.5] }, { ...example, treadling: [4] },
    { ...example, treadling: ["2"] }, { ...example, threading: Array(3) },
    { ...example, tieup: Array(4) }, { ...example, tieup: [badRow, ...example.tieup.slice(1)] },
    { ...example, tieup: [...example.tieup.slice(1), Array(4)] },
    { ...example, tieup: example.tieup.slice(1) }
  ]) {
    assert.equal(Loom.validate(invalid), false, JSON.stringify(invalid));
  }
});

test("editing a copy preserves the source draft and its nested tie-up rows", () => {
  const original = draft();
  const copy = Loom.clone(original);
  assert.deepEqual(copy, original);
  copy.threading.reverse();
  copy.treadling.reverse();
  copy.tieup[0][0] = false;
  assert.deepEqual(original, draft());
});

test("plain weave has a one-crossing float on each face", () => {
  assert.deepEqual(Loom.analyze(draft()), { warpFloat: 1, weftFloat: 1, warpShare: 0.5 });
});

test("warp floats span the repeat boundary vertically", () => {
  const example = draft();
  example.treadling = [0, 1, 0, 0];
  assert.deepEqual(Loom.analyze(example), { warpFloat: 3, weftFloat: 1, warpShare: 0.5 });
});

test("weft floats span the repeat boundary horizontally", () => {
  const example = draft();
  example.threading = [0, 1, 0, 0];
  assert.deepEqual(Loom.analyze(example), { warpFloat: 1, weftFloat: 3, warpShare: 0.5 });
});

test("reverse-face floats are included even when every strand binds", () => {
  const example = draft();
  example.threading = [0, 1, 2, 3];
  example.treadling = [0, 1, 2, 3];
  example.tieup = [
    [true, false, false, false],
    [false, true, false, false],
    [false, false, true, false],
    [false, false, false, true]
  ];
  assert.deepEqual(Loom.analyze(example), { warpFloat: 3, weftFloat: 3, warpShare: 0.25 });
});

test("threads left above or below the other system throughout the repeat are unbound", () => {
  const example = draft();
  example.tieup[0][1] = true;
  assert.deepEqual(Loom.analyze(example), { warpFloat: Infinity, weftFloat: Infinity, warpShare: 0.75 });
  example.threading = [0];
  example.treadling = [1];
  assert.deepEqual(Loom.analyze(example), { warpFloat: Infinity, weftFloat: Infinity, warpShare: 0 });
});
