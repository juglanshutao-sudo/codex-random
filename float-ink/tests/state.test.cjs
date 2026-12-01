const { test } = require("node:test");
const assert = require("node:assert/strict");
const state = require("../src/state.js");

const base = { id: "stone", seed: 1847 };
const drop = { type: "drop", x: 0.42, y: 0.28, r: 0.04, color: "#384f68" };
const stroke = { type: "stylus", x: 0.1, y: 0.2, dx: 0.25, dy: -0.15, r: 0.03 };
const comb = { ...stroke, type: "comb" };
const bath = { type: "bath", id: "stone", seed: 100 };

test("new state starts with the default recipe and empty undo and redo stacks", () => {
  const start = state.create();
  assert.deepEqual(state.recipe(start), { ...base, ops: [] });
  assert.equal(start.history.length, 0);
  assert.equal(start.cursor, 0);
  assert.equal(state.undo(start), start);
  assert.equal(state.redo(start), start);
});

test("changing bath clears active marks and undo restores the preceding bath", () => {
  const first = state.append(state.create(), drop);
  const fresh = state.append(first, bath);
  const worked = state.append(fresh, comb);
  assert.deepEqual(state.recipe(worked), { id: "stone", seed: 100, ops: [comb] });
  const beforeComb = state.undo(worked);
  assert.deepEqual(state.recipe(beforeComb), { id: "stone", seed: 100, ops: [] });
  const beforeBath = state.undo(beforeComb);
  assert.deepEqual(state.recipe(beforeBath), { ...base, ops: [drop] });
  assert.equal(beforeBath.cursor, 1);
  assert.deepEqual(state.recipe(state.redo(state.redo(beforeBath))), state.recipe(worked));
  assert.equal(state.redo(worked), worked);
});

test("editing after undo discards the abandoned branch and preserves the original", () => {
  const two = state.append(state.append(state.create(), drop), bath);
  const branch = state.append(state.undo(two), stroke);
  assert.deepEqual(state.recipe(branch), { ...base, ops: [drop, stroke] });
  assert.equal(branch.history.length, 2);
  assert.equal(branch.cursor, 2);
  assert.equal(state.redo(branch), branch);
  assert.deepEqual(state.recipe(two), { id: "stone", seed: 100, ops: [] });
});

test("inserting a mutable operation takes a snapshot", () => {
  const mutable = { ...drop };
  const first = state.append(state.create(), mutable);
  mutable.x = 0.8;
  assert.deepEqual(state.recipe(first), { ...base, ops: [drop] });
});

test("a saved draft restores its position, redo stack, and rendering recipe", () => {
  const cursor = state.undo(state.append(state.append(state.create(), drop), comb));
  const saved = state.serialize(cursor);
  const loaded = state.restore(saved);
  assert.equal(loaded.cursor, 1);
  assert.deepEqual(state.recipe(loaded), { ...base, ops: [drop] });
  assert.deepEqual(state.recipe(state.redo(loaded)), { ...base, ops: [drop, comb] });
  assert.equal(state.serialize(loaded), saved);
});

test("damaged draft headers, cursors, and inactive history entries fail restoration", () => {
  const draft = JSON.parse(state.serialize(state.create()));
  assert.throws(() => state.restore("{"), /JSON/i);
  for (const [fields, explanation] of [
    [{ format: "another-studio" }, /format/i],
    [{ version: 999 }, /version/i],
    [{ history: null }, /history/i],
    [{ cursor: -1 }, /cursor/i],
    [{ cursor: 1 }, /cursor/i],
    [{ cursor: 0.5 }, /cursor/i],
    [{ base: { id: "stone", seed: 3.4 } }, /seed/i],
    [{ history: [{ ...drop, r: 1 }] }, /radius/i],
    [{ history: [{ ...drop, type: "bogus" }] }, /action/i],
    [{ history: Array(129).fill(drop) }, /128/]
  ]) {
    assert.throws(() => state.restore(JSON.stringify({ ...draft, ...fields })), explanation);
  }
});

test("marks validate radius, color, start and endpoint coordinates", () => {
  for (const [op, explanation] of [
    [{ ...drop, x: -0.001 }, /x/i],
    [{ ...drop, y: 0.67 }, /y/i],
    [{ ...drop, x: "0.5" }, /x/i],
    [{ ...drop, r: 0.00049 }, /radius/i],
    [{ ...drop, r: 0.25001 }, /radius/i],
    [{ ...drop, color: "#fff" }, /color/i],
    [{ ...stroke, dx: Infinity }, /dx/i],
    [{ ...stroke, dy: -0.201 }, /end/i],
    [{ ...comb, dx: 0.901 }, /end/i],
    [{ type: "bath", id: "stone", seed: -1 }, /seed/i]
  ]) {
    assert.throws(() => state.append(state.create(), op), explanation);
  }
  for (const op of [
    { ...drop, x: 0, y: 2 / 3, r: 0.0005 },
    { ...drop, x: 1, y: 0, r: 0.25 },
    { ...stroke, x: 0.8, dx: 0.2 + Number.EPSILON },
    { ...comb, y: 0.2, dy: -0.2 - Number.EPSILON }
  ]) {
    assert.doesNotThrow(() => state.append(state.create(), op));
  }
});

test("a full history rejects new actions and allows an edit after undo", () => {
  let full = state.create();
  for (let i = 0; i < 128; i++) full = state.append(full, i % 2 ? bath : drop);
  assert.equal(full.cursor, 128);
  assert.throws(() => state.append(full, drop), /128.*undo/i);
  assert.equal(state.restore(state.serialize(full)).cursor, 128);
  const replacement = state.append(state.undo(full), comb);
  assert.equal(replacement.cursor, 128);
  assert.equal(replacement.history.length, 128);
  assert.deepEqual(state.recipe(replacement).ops, [drop, comb]);
});
