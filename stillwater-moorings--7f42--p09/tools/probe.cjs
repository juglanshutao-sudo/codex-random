const assert = require("node:assert/strict");
const t = require("../engine.js");
const cases = [
  ["First tide", ["S>*.D"]],
  ["Turn before casting off", ["#*#", "S^D", "###"]],
  ["Lee berth", ["S.M<>*D"]],
];
for (const [name, rows] of cases) {
  const c = t.chart(rows);
  const results = Object.fromEntries(
    Object.entries({
      normal: {},
      still: { still: true },
      noHold: { noWait: true },
    }).map(([k, v]) => [k, t.search(c, t.initial(c), v)]),
  );
  assert.notEqual(results.normal.route, null);
  console.log(JSON.stringify({ name, rows, results }));
}
