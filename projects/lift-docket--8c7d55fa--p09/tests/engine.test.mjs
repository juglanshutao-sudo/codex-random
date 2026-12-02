import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  actions,
  advance,
  begin,
  grade,
  replay,
  tally,
  ticketState,
} from "../engine.mjs";
const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const shifts = read("../shifts.json"),
  proofs = read("../evidence/oracle.json");
for (const [i, shift] of shifts.entries())
  test("独立搜索见证 · " + shift.title, () => {
    const result = replay(shift, proofs[i].path).at(-1);
    assert.equal(result.minute, proofs[i].earliest);
    assert.equal(tally(shift, result).score, shift.people.length * 100);
    assert.equal(grade(shift, result), "全员准点");
    assert.deepEqual(actions(shift, result), []);
  });
test("接客截止含端点，不能提前接尚未到站的人", () => {
  const first = shifts[0],
    wait = advance(first, begin(first), "wait");
  assert.ok(actions(first, wait).includes("board-a"));
  const second = advance(first, wait, "wait");
  assert.ok(!actions(first, second).includes("board-a"));
  assert.equal(ticketState(first, second, 0), "missed");
  assert.equal(ticketState(first, second, 1), "waiting");
});
test("延误者占座，超时下车记四十分", () => {
  const s = shifts[0],
    frame = replay(s, ["board-a", "up", "board-b", "wait"]).at(-1);
  assert.equal(tally(s, frame).aboard, 2);
  const end = advance(s, frame, "up");
  assert.equal(tally(s, end).late, 1);
  assert.equal(tally(s, end).score, 140);
});
test("满载经过有客层不能再上人", () => {
  const s = shifts[1];
  const frame = replay(s, ["board-a", "down", "board-b", "down"]).at(-1);
  assert.equal(tally(s, frame).aboard, 2);
  assert.ok(!actions(s, frame).includes("board-c"));
});
test("楼层边界和非法路线不会改变旧状态", () => {
  const shift = shifts[0],
    s = begin(shift);
  assert.throws(() => advance(shift, s, "down"));
  assert.throws(() => replay(shift, ["board-x"]));
  assert.throws(() => replay(shift, null));
  assert.throws(() => replay(shift, Array(11).fill("wait")));
  assert.equal(s.minute, 0);
  assert.ok(!actions(shifts[1], begin(shifts[1])).includes("up"));
});
test("最后一分钟先下车再关班；滞留乘客不计分", () => {
  const shift = {
    start: 1,
    limit: 2,
    people: [
      { id: "a", name: "甲", from: 1, to: 2, release: 0, close: 1, ride: 1 },
    ],
  };
  const final = replay(shift, ["board-a", "up"]).at(-1);
  assert.equal(tally(shift, final).score, 100);
  const missed = replay(shift, ["board-a", "wait"]).at(-1);
  assert.equal(ticketState(shift, missed, 0), "stranded");
  assert.equal(tally(shift, missed).over, true);
});

test("操作预告在截止前发现不可挽回的延误，并与实际下客交叉核对", async () => {
  const { forecast } = await import("../engine.mjs");
  const s = shifts[0],
    before = replay(s, ["board-a", "up", "board-b"]).at(-1);
  assert.deepEqual(forecast(s, before, "wait").effects, ["裁缝将延误"]);
  assert.deepEqual(forecast(s, before, "up").effects, [
    "胶片员准时下车",
    "裁缝准时下车",
  ]);
  assert.equal(tally(s, advance(s, before, "up")).score, 200);
  const fork = forecast(shifts[2], begin(shifts[2]), "board-e");
  assert.ok(fork.effects.includes("放映员离站"));
});
