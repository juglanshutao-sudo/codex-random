const assert = require("node:assert/strict");
const P = require("../engine");
const start = P.start("BRACKEN-17");
const before = JSON.stringify(start);
const lines = P.compareServices(start, 3, "0");
assert.deepEqual(
  lines.map((l) => l.shifts.map((r) => [r.action.id, r.code, r.profit])),
  [
    [
      [3, "0", 18],
      [2, "10", 21],
      [5, "110", 12],
    ],
    [
      [3, "00", 14],
      [2, "10", 21],
      [1, "01", 19],
    ],
  ],
);
assert.deepEqual(
  lines.map((r) => r.leadChange),
  [9, 12],
);
assert.equal(JSON.stringify(start), before);
for (const line of lines) {
  let s = start;
  for (const shift of line.shifts) s = P.apply(s, shift.action);
  assert.equal(s.scores[0] - s.scores[1], line.leadChange);
}
// After the clock expires, simulation must stop even if addresses remain.
let late = start;
for (let i = 0; i < 9; i++) late = P.apply(late, { mode: "pass" });
const finalAction = P.legal(late).find((a) => a.mode === "branch");
const last = P.compareServices(late, finalAction.id, finalAction.code);
assert(
  last.every(
    (l) => l.shifts.length === 1 && l.leadChange === l.shifts[0].profit,
  ),
);
assert.deepEqual(P.compareServices(start, 1, "111"), []);
console.log(
  "BRACKEN-17 shift 1, order #3, terminal 0. Direct +18, -21, +12 = +9. Branch +14, -21, +19 = +12.",
);
console.log(
  "Both lines executed legally. Branch reply uses reserved 01. Illegal district, unchanged input and one-shift office close verified.",
);
