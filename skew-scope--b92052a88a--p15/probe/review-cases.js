"use strict";
const assert=require("node:assert/strict");
const {simulate}=require("../engine");
const {inspect,repair}=require("../alignment");
const cases=[
  {name:"review_late",A:[[2,3]],B:[[5],[7]],rowOffsets:[2],colOffsets:[2]},
  {name:"review_early",A:[[2,3]],B:[[5],[7]],rowOffsets:[-2],colOffsets:[-2]},
  {name:"review_relative",A:[[2,3]],B:[[5],[7]],rowOffsets:[1],colOffsets:[0]},
  {name:"preserve_majority",A:[[0,-2],[2,1]],B:[[2,3],[2,3]],rowOffsets:[-2,1],colOffsets:[-2,-2]},
  {name:"equal_values",...require("../examples/coincidence.json")}
];
const rows=cases.map(input=>{
  const before=simulate(input), plan=inspect(before.config);
  const after=simulate(repair(before.config));
  assert.deepEqual(after.actual,after.expected);assert.equal(after.firstCross,null);
  assert.equal(after.missing.flat(2).length,0);
  return {name:input.name,plan,before:before.actual,expected:before.expected,
    first:before.firstDeviation,cross:before.firstCross,after:after.actual,
    rowOffsets:after.config.rowOffsets,colOffsets:after.config.colOffsets,afterFirst:after.firstDeviation};
});
assert.deepEqual(rows.map(r=>r.before[0][0]),[31,31,14,-4,12]);
assert.deepEqual(rows.map(r=>r.plan.mode),["common","common","relative","relative","relative"]);
assert.deepEqual(rows.map(r=>r.plan.edits.length),[0,0,1,1,1]);
assert.equal(rows[3].plan.target,-2);
console.log(JSON.stringify(rows,null,2));
