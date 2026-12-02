import test from "node:test";
import assert from "node:assert/strict";
import {
  fromRows,
  slides,
  seals,
  moves,
  play,
  winner,
  analyze,
  choose,
  openCount,
} from "../src/engine.js";
import { CHARTS, seeded } from "../src/charts.js";
const line = (row) => fromRows([row, ...Array(6).fill("#######")]);
test("queen ray stops at opponent, cliffs and board edge", () => {
  const s = line("C..T..#");
  assert.deepEqual(slides(s), [1, 2]);
  assert.deepEqual(seals(s, 2), [1, 0]);
  assert.throws(() => play(s, { to: 1, seal: 4 }));
  assert.throws(() => play(s, { to: 3, seal: 1 }));
});
test("source and square beyond source are legal seals", () => {
  const s = line(".C...T#");
  assert.ok(seals(s, 3).includes(0));
  assert.ok(seals(s, 3).includes(1));
  const next = play(s, { to: 3, seal: 1 });
  assert.equal(next.terrain[1], "x");
  assert.equal(s.terrain[1], ".");
  assert.equal(next.turn, 1);
});
test("separation does not prematurely score territory", () => {
  const s = line("C..#T.#");
  assert.equal(analyze(s).islands.length, 2);
  assert.deepEqual(analyze(s).counts, {
    coral: 2,
    tide: 1,
    shared: 0,
    stranded: 0,
  });
  assert.equal(winner(s), null);
  const m = play(s, { to: 2, seal: 0 });
  assert.equal(winner(m), null);
  const t = play(m, { to: 5, seal: 4 });
  assert.equal(winner(t), null);
  assert.equal(winner(play(t, { to: 1, seal: 2 })), 0);
});
test("seeded openings are reproducible connected and rotationally symmetric", () => {
  const charts = new Set();
  for (let n = 0; n < 100; n++) {
    const chart = seeded(n);
    assert.deepEqual(chart, seeded(n));
    const s = fromRows(chart.rows);
    assert.equal(analyze(s).islands.length, 1);
    assert.equal([...s.terrain].reverse().join(""), s.terrain);
    assert.ok(slides(s).length);
    charts.add(s.terrain);
  }
  assert.ok(charts.size > 50);
});
test("each move consumes precisely one free cell, finishes and has a legal reply when playable", () => {
  for (const chart of Object.values(CHARTS)) {
    let s = fromRows(chart.rows);
    let n = 0;
    while (winner(s) === null) {
      const legal = moves(s);
      const m = legal[(n++ * 7) % legal.length];
      const t = play(s, m);
      assert.equal(openCount(t), openCount(s) - 1);
      s = t;
      assert.ok(n < 48);
    }
    assert.equal(choose(s), null);
  }
});
import { solveEndgame } from "../src/engine.js";
import { STUDIES } from "../src/charts.js";
import { readRecord, fresh } from "../src/record.js";
test("each authored study has exactly one winning first turn against full search", () => {
  for (const [name, study] of Object.entries(STUDIES)) {
    const s = fromRows(study.rows),
      winning = solveEndgame(s).filter((m) => m.value > 0);
    assert.equal(winning.length, 1, name);
    assert.deepEqual(choose(s), winning[0].move);
  }
});
test("replay validates every turn before installing a record", () => {
  const r = fresh("shoal", "duet");
  r.moves = [{ to: 16, seal: 15 }];
  const loaded = readRecord(r);
  assert.equal(loaded.states[1].terrain[15], "x");
  for (const bad of [
    { ...r, moves: [{ to: 0, seal: 1 }] },
    { ...r, chart: "constructor" },
    { ...r, mode: "mismatch" },
    { ...r, format: "future" },
  ])
    assert.throws(() => readRecord(bad));
  assert.equal(readRecord(r).record.moves.length, 1);
});
