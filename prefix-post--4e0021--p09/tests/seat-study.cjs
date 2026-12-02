/* Paired seat study. Run locally for deterministic CSV and console summaries. */
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const P = require("../engine");
const seedCount = 40;
const pairs = [
  [1, 2],
  [1, 3],
  [2, 3],
];
const rows = [
  "seed,office,policy_A_depth,policy_B_depth,A_first_scores_A_minus_B,A_second_scores_A_minus_B",
];
function play(seed, office, firstPolicy, secondPolicy) {
  let state = P.start(seed, office);
  while (!P.ended(state)) {
    const policy = P.seat(state) === 0 ? firstPolicy : secondPolicy;
    state = P.apply(state, P.choose(state, policy));
  }
  return state.scores[0] - state.scores[1];
}
for (const [a, b] of pairs) {
  const stats = {
    A: a,
    B: b,
    pairs: 0,
    firstWins: 0,
    draws: 0,
    secondWins: 0,
    bothFirstWin: 0,
    bothSecondWin: 0,
    firstScoreSum: 0,
  };
  for (let i = 0; i < seedCount; i++) {
    const seed = `SEAT-${String(i).padStart(2, "0")}`;
    for (let office = 0; office < P.OFFICES.length; office++) {
      const firstA = play(seed, office, a, b);
      const firstB = play(seed, office, b, a);
      stats.pairs++;
      stats.firstScoreSum += firstA + firstB;
      stats.bothFirstWin += firstA > 0 && firstB > 0 ? 1 : 0;
      stats.bothSecondWin += firstA < 0 && firstB < 0 ? 1 : 0;
      for (const margin of [firstA, firstB]) {
        if (margin > 0) stats.firstWins++;
        else if (margin < 0) stats.secondWins++;
        else stats.draws++;
      }
      rows.push([seed, office + 1, a, b, firstA, -firstB].join(","));
    }
  }
  console.log(
    JSON.stringify({
      ...stats,
      meanFirstSeatMargin: stats.firstScoreSum / (2 * stats.pairs),
    }),
  );
}
assert.equal(rows.length - 1, seedCount * 3 * pairs.length);
const csv = rows.join("\n") + "\n";
const file = path.join(__dirname, "../evidence/seat-pairs.csv");
if (process.argv.includes("--write")) fs.writeFileSync(file, csv);
else assert.equal(csv, fs.readFileSync(file, "utf8"));
