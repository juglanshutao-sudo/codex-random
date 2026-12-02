const assert = require("node:assert/strict");
const t = require("../engine.js"),
  levels = require("../levels.js");
const proof = levels.map((l, i) => {
  const c = t.chart(l.rows),
    initial = t.initial(c),
    best = t.search(c),
    still = t.search(c, initial, { still: true }),
    noWait = t.search(c, initial, { noWait: true });
  assert.ok(best.route);
  let s = initial,
    holds = [],
    drops = [],
    pushes = 0,
    trace = [];
  for (const a of best.route) {
    const next = t.step(c, s, a);
    assert.ok(next);
    if (a === "H") holds.push(c.cells[s.p]);
    if (next.mail !== s.mail)
      drops.push(l.recipients[c.letters.indexOf(next.p)]);
    if (next.pushed) pushes++;
    trace.push({
      action: a,
      from: s.p,
      entry: next.entry,
      to: next.p,
      tide: s.tide,
      mail: next.mail,
    });
    s = next;
  }
  assert.ok(t.won(c, s));
  assert.equal(t.step(c, s, "H"), null);
  assert.equal(t.search(c, s).route, "");
  assert.equal(drops.length, c.letters.length);
  if ([2, 4].includes(i)) assert.equal(noWait.route, null);
  if (i === 4) assert.ok(holds.includes("M"));
  return {
    chart: i + 1,
    name: l.name,
    par: best.route.length,
    route: best.route,
    expanded: best.examined,
    noWait,
    still,
    drops,
    holds,
    pushes,
    trace,
  };
});
const corridor = t.chart(["S>*.D"]),
  initial = t.initial(corridor);
assert.equal(t.step(corridor, initial, "W"), null);
assert.equal(t.step(corridor, initial, "N"), null);
assert.equal(t.step(corridor, initial, "Q"), null);
const advance = t.step(corridor, initial, "E");
assert.equal(advance.entry, 1);
assert.equal(advance.p, 2);
assert.equal(advance.mail, 1);
assert.equal(t.step(corridor, advance, "H"), null);
const held = t.step(corridor, initial, "H");
assert.equal(t.step(corridor, held, "E").p, 0);
assert.equal(t.step(t.chart(["S^*D"]), initial, "E").p, 1);
console.log(JSON.stringify(proof, null, 2));
