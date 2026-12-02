const assert = require("node:assert/strict");
const { exhibits, witnesses, findings } = require("../story");
const desk = require("../engine");
const summary = { routes: 0, filings: {}, example: {} };
function enumerate(route) {
  for (let i = 0; i < route.length; i++) {
    const r = desk.reply(route, i);
    for (const item of r.citations)
      assert(desk.holdings(route.slice(0, i + 1), r.who).includes(item));
    assert.deepEqual(r, desk.reply(route.slice(0, i + 1), i));
  }
  if (route.length < 4) {
    assert.throws(() => desk.ending(route, "hold"));
    Object.keys(witnesses).forEach((w) => enumerate(desk.send(route, w)));
    return;
  }
  summary.routes++;
  assert.throws(() => desk.send(route, "orla"));
  assert.equal(
    new Set(Object.keys(witnesses).flatMap((w) => desk.holdings(route, w)))
      .size,
    4,
  );
  for (const f of findings) {
    const eligible = f.items.every(
      (id) => route[exhibits.findIndex((item) => item.id === id)] === f.witness,
    );
    if (!eligible) {
      assert.throws(() => desk.ending(route, f.id));
      continue;
    }
    const ending = desk.ending(route, f.id);
    summary.filings[f.id] = (summary.filings[f.id] || 0) + 1;
    if (!summary.example[f.id]) summary.example[f.id] = { route, ending };
    assert(desk.validFile({ route, choice: f.id }));
    assert.equal(ending.id, f.id);
  }
}
enumerate([]);
assert.deepEqual(summary.filings, { listen: 9, hold: 81, table: 9, return: 9 });
for (const malformed of [
  null,
  {},
  ["toString"],
  [["orla"]],
  new Array(2),
  ["may", "may", "may", "may", "may"],
])
  assert(!desk.validRoute(malformed));
assert(!desk.validFile({ route: [], choice: "hold" }));
assert.throws(() => desk.reply(["may"], 1));
assert.throws(() => desk.send([], "nobody"));
console.log(JSON.stringify(summary, null, 2));
