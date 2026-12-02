import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createState, legal, play, choices, replay} from "../engine.mjs";

const cases = JSON.parse(readFileSync(0, "utf8"));
for (const {board, history, won, prices, tricks, turn} of cases) {
  const state = replay(board, history);
  const where = JSON.stringify({board, history});
  assert.equal(state.won, won, where);
  assert.equal(state.tricks.length, tricks, where);
  assert.deepEqual([...legal(state)].sort(), Object.keys(prices).sort(), where);
  assert.deepEqual({...choices(state)}, prices, where);
  if (turn !== null) assert.equal(state.turn, turn, where);
}
console.log(`Independent whole-trick oracle agrees with JS on ${cases.length} prefix states.`);

const board = {hands: [["H2", "SA"], ["H3", "SK"], ["H4", "S2"], ["H5", "SQ"]], leader: 0, trump:"N", target:1};
const initial = createState(board);
const original = JSON.stringify(initial);
const after = play(initial, "H2");
assert.equal(JSON.stringify(initial), original, "move must preserve the earlier state");
assert.deepEqual(legal(after), ["H3"]);
const full = ["H2","H3","H4","H5","SQ","SA","SK","S2"].map((card,i) => ({
  seat: [0,1,2,3,3,0,1,2][i], card
}));
assert.equal(replay(board, full).tricks.length, 2);
const rejects = [
  ["revoke", () => play(after, "SK")],
  ["opponent's card", () => play(initial, "H3")],
  ["out of turn", () => replay(board, [{seat:1, card:"H2"}])],
  ["replayed card", () => replay(board, [{seat:0,card:"H2"},{seat:1,card:"H2"}])],
  ["duplicate deal", () => createState({...board, hands: [["H2","H2"], ...board.hands.slice(1)]})],
  ["invalid rank", () => createState({...board, hands: [["H1","SA"], ...board.hands.slice(1)]})],
  ["unequal hand lengths", () => createState({...board, hands:[["H2"], ...board.hands.slice(1)]})],
  ["invalid trump", () => createState({...board, trump:"X"})],
  ["invalid opening seat", () => createState({...board, leader:4})],
  ["moves beyond last trick", () => replay(board,[...full,{seat:0,card:"H2"}])],
];
for (const [name, check] of rejects) assert.throws(check, name);
console.log(`Immutability, follow-suit restriction, and ${rejects.length} invalid input checks passed.`);

function finish(hands, trump, cards) {
  let state = createState({hands, trump, leader:0, target:1});
  for (const card of cards) state = play(state, card);
  return state;
}
assert.equal(finish([["D2"],["CA"],["C2"],["SK"]],"N",["D2","CA","C2","SK"]).won, 1);
assert.equal(finish([["DA"],["S2"],["S3"],["SA"]],"S",["DA","S2","S3","SA"]).won, 0);
let voidHand = play(createState({hands:[["D2","D3"],["S2","C2"],["D5","D6"],["D7","D8"]],
                                leader:0, trump:"S", target:1}),"D2");
assert.deepEqual([...legal(voidHand)].sort(), ["C2","S2"]);
console.log("Off-suit ace at NT, overruff, and optional ruff verified.");
