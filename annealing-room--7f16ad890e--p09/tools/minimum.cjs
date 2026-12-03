const assert = require("node:assert/strict");
const engine = require("../engine.js");
const levels = require("../levels.js");
const certificate = require("../evidence/v0-certificate.json");
levels.forEach((level, i) => {
  const routes = certificate[i].wins;
  const costs = routes.map(route => [...route].filter(action => action !== "0").length);
  const optimum = engine.minimumBoards(level);
  assert.equal(optimum, Math.min(...costs));
  console.log(level.name, "最低用板", optimum, "块 · 达标路线", costs.filter(cost => cost === optimum).length, "/", routes.length);
});
