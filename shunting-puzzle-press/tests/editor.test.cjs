const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const engine = require("../engine.js");

const browser = {RailEngine: engine};
vm.runInNewContext(fs.readFileSync(require.resolve("../editor.js"), "utf8"), {window: browser});
const {decode} = browser.YardEditor;

test("a shared dispatch code reproduces the exact yard and manifest", () => {
  const code = "NY-12345.6.0-6532";
  const dispatch = decode(code);
  assert.equal(dispatch.id, "custom-" + code);
  assert.equal(JSON.stringify(dispatch.initial), JSON.stringify({head: [], sidings: [[0, 1, 2, 3, 4], [5], []]}));
  assert.equal(JSON.stringify(dispatch.target), "[5,4,2,1]");
  assert.equal(dispatch.par, 11);
  const route = engine.solve(dispatch.initial, dispatch.target);
  assert.equal(route.length, dispatch.par);
  assert.ok(engine.solved(route.reduce(engine.apply, dispatch.initial), dispatch.target));
});

test("sharing a fixed order preserves its minimum move count", () => {
  const digits = row => row.map(car => car + 1).join("") || "0";
  for (const level of engine.levels) {
    const code = "NY-" + level.initial.sidings.map(digits).join(".") + "-" + digits(level.target);
    assert.equal(decode(code).par, level.par);
  }
});

test("invalid, ambiguous and already-completed dispatch codes are rejected", () => {
  for (const code of [null, "", "NY-12345.66.0-6532", "NY-123.4567.0-234",
    "NY-1234.50.6-432", "NY-1234.5.6-442", "NY-1234.5.6-12",
    "NY-123.45.6-123", "ny-23.14.56-123", "NY-23.14.56-123\n"]) {
    assert.equal(decode(code), null, JSON.stringify(code));
  }
});
