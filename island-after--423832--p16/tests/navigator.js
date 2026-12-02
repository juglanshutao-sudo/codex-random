// A repeatable playability sample. Uniform legal turns are the comparison player.
import { performance } from "node:perf_hooks";
import { fromRows, choose, moves, play, winner } from "../src/engine.js";
import { CHARTS, seeded } from "../src/charts.js";
let rng = 20261202;
function random() {
  rng = (Math.imul(1664525, rng) + 1013904223) >>> 0;
  return rng / 4294967296;
}
let longest = 0,
  turns = 0;
for (const ai of [0, 1]) {
  let wins = 0;
  for (let game = 0; game < 16; game++) {
    const chart = [...Object.values(CHARTS), seeded(game)][game % 4];
    let s = fromRows(chart.rows);
    while (winner(s) === null) {
      let move;
      if (s.turn === ai) {
        const start = performance.now();
        move = choose(s);
        longest = Math.max(longest, performance.now() - start);
        turns++;
      } else {
        const available = moves(s);
        move = available[Math.floor(random() * available.length)];
      }
      s = play(s, move);
    }
    if (winner(s) === ai) wins++;
  }
  console.log(
    "Navigator as " +
      (ai === 0 ? "Coral" : "Tide") +
      ": " +
      wins +
      "/16 wins against uniformly random legal turns.",
  );
}
console.log(
  turns +
    " searched replies; slowest " +
    Math.round(longest) +
    " ms on this run.",
);
