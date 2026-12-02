const assert = require("node:assert/strict");
const engine = require("./engine.js");
const levels = require("./levels.js");
const cases = require("./evidence/core-probe.json");
for(const [i,level] of levels.entries()){
  const board=engine.blank(level);
  assert(engine.valid(level,board));
  assert.equal(engine.examine(level,board).won,false);
  for(const [id,group] of Object.entries(cases[i].solution)) {
    for(const cell of group) board[cell]=Number(id);
  }
  assert(engine.examine(level,board).won);
  const malformed=board.slice();
  malformed[level.wells[0]]=-1;
  assert(!engine.valid(level,malformed));
  assert(!engine.valid(level,[]));
  assert(!engine.valid(level,{}));
  for(const invalid of [9,1.4,"1",null,-2]) {
    const bad=board.slice(); bad[level.flowers[0]]=invalid;
    assert(!engine.valid(level,bad));
  }
}
const l=levels[0];
const b=engine.blank(l);
b[3]=0;
assert.equal(engine.examine(l,b).regions[0].connected,false);
assert.equal(engine.adjacent(l,3).includes(4),false);
console.log("Four completed maps, corrupt saves, disconnected plots and wrap boundary passed.");
for (const [i, level] of levels.entries()) {
  const partial = engine.blank(level);
  const solution = engine.complete(level, partial);
  assert(solution && engine.examine(level,solution).won);
  for (const [region,cells] of Object.entries(cases[i].solution)) {
    for (const cell of cells) assert.equal(solution[cell],Number(region));
  }
  const cell = partial.findIndex(x => x === -1);
  partial[cell] = (solution[cell]+1)%level.wells.length;
  assert.equal(engine.complete(level,partial),null);
}
