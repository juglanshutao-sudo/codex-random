const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const Loom = require("../loom.js");
const file = path.join(__dirname, "../compiler.js");
const compiler = require(file);

function face(draft) {
  return draft.treadling.map((_, y) => draft.threading.map((_, x) => Loom.warpOnTop(draft, x, y)));
}

test("the classic script compiles one constant warp without any dependencies", () => {
  const context = {};
  vm.runInNewContext(fs.readFileSync(file, "utf8"), context);
  const result = context.WeaveCompiler.compile([[false]]);
  assert.equal(result.shafts, 1);
  assert.equal(result.treadles, 1);
  assert.equal(result.draft.name, "反推织样");
  assert.equal(result.draft.warp, "#263f69");
  assert.equal(result.draft.weft, "#eee0bf");
  assert.equal(Loom.validate(result.draft), true);
  assert.equal(Loom.warpOnTop(result.draft, 0, 0), false);
});

test("first-occurrence grouping recovers repeated rows, repeated columns and constant threads", () => {
  const matrix = Object.freeze([
    Object.freeze([true, false, true, true]),
    Object.freeze([true, false, true, true]),
    Object.freeze([false, true, false, true])
  ]);
  const options = Object.freeze({ name: "布", warp: "#abcDEF", weft: "#987654" });
  const result = compiler.compile(matrix, options);
  assert.equal(result.shafts, 3);
  assert.equal(result.treadles, 2);
  assert.deepEqual(result.shaftGroups, [0, 1, 0, 2]);
  assert.deepEqual(result.treadleGroups, [0, 0, 1]);
  assert.deepEqual(result.draft.threading, result.shaftGroups);
  assert.deepEqual(result.draft.treadling, result.treadleGroups);
  assert.deepEqual(result.draft.tieup, [
    [true, false, true, false], [false, true, true, false],
    [false, false, false, false], [false, false, false, false]
  ]);
  assert.equal(result.draft.name, options.name);
  assert.equal(result.draft.warp, options.warp);
  assert.equal(result.draft.weft, options.weft);
  assert.deepEqual(face(result.draft), matrix);
});

test("a fifth shaft or treadle reports exact requirements and leaves the draft unavailable", () => {
  const matrix = [
    [false, false, false, false, true],
    [false, false, true, true, false],
    [false, true, false, true, false]
  ];
  const transpose = matrix[0].map((_, x) => matrix.map(row => row[x]));
  assert.deepEqual(compiler.compile(matrix), {
    shafts: 5, treadles: 3, draft: null, shaftGroups: [0, 1, 2, 3, 4], treadleGroups: [0, 1, 2]
  });
  assert.deepEqual(compiler.compile(transpose), {
    shafts: 3, treadles: 5, draft: null, shaftGroups: [0, 1, 2], treadleGroups: [0, 1, 2, 3, 4]
  });
});

test("handles both maximum dimensions and counts beyond the fourth class", () => {
  const identity = Array.from({ length: 64 }, (_, y) => Array.from({ length: 64 }, (_, x) => x === y));
  const requirements = compiler.compile(identity);
  assert.equal(requirements.shafts, 64);
  assert.equal(requirements.treadles, 64);
  assert.equal(requirements.draft, null);
  const constant = identity.map(row => row.map(() => true));
  const bound = compiler.compile(constant);
  assert.equal(bound.shafts, 1);
  assert.equal(bound.treadles, 1);
  assert.equal(Loom.validate(bound.draft), true);
  assert.deepEqual(face(bound.draft), constant);
});

test("malformed matrices and options identify the problem in Chinese", () => {
  for (const matrix of [
    1, null, {}, [], [[]], [[true], []], [true], Array(3), [Array(2)], [[1]],
    [[true], [true, false]], [Array(65).fill(false)], Array(65).fill([true])
  ]) {
    assert.throws(() => compiler.compile(matrix), /[\u4e00-\u9fff]/u);
  }
  for (const options of [
    null, [], "名字", { unknown: 3 }, { name: 1 }, { name: "  " }, { name: "名\n字" },
    { name: "字".repeat(41) }, { warp: "#123" }, { weft: 0x123456 }
  ]) {
    assert.throws(() => compiler.compile([[true]], options), /[\u4e00-\u9fff]/u);
  }
});

test("all 65,536 four-by-four face readings compile exactly with minimal shaft and treadle counts", () => {
  for (let bits = 0; bits < 65536; bits++) {
    const matrix = Array.from({ length: 4 }, (_, y) =>
      Array.from({ length: 4 }, (_, x) => Boolean(bits & (1 << (y * 4 + x)))));
    const result = compiler.compile(matrix);
    const rows = new Set([0, 4, 8, 12].map(shift => (bits >> shift) & 0xf));
    const columns = new Set([0, 1, 2, 3].map(shift => (bits >> shift) & 0x1111));
    assert.equal(result.shafts, columns.size, String(bits));
    assert.equal(result.treadles, rows.size, String(bits));
    assert.equal(Loom.validate(result.draft), true, String(bits));
    assert.deepEqual(face(result.draft), matrix, String(bits));
  }
});
