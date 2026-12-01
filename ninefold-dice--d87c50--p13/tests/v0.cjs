const assert = require("node:assert/strict");
const g = require("../engine.js");
const matrix = g.dice.map((_, i) => g.dice.map((_, j) => g.chance(i, j)));
for (let i = 0; i < 4; i++) assert(matrix[i][(i + 1) % 4] > 36);
console.log(JSON.stringify({version:"V0", names:g.dice.map(d=>d.name), winUnitsOutOf72:matrix}, null, 2));
