"use strict";
const assert=require("node:assert/strict");
const {study,parseMatrix}=require("../model");
for(const entry of ["", "1,\n2,5", "1\t2\n2\t", "a,2\n4,6", "1,NaN\n2,3"]) {
  assert.throws(()=>study(parseMatrix(entry)));
}
for(const grid of [[[1,2]], [[1],[2]], [[1,2],[2]], [[1,Infinity],[2,0]]])
  assert.throws(()=>study(grid));
const sample=[[0,2],[2,4],[4,6]];
for(const k of [-1,0,201,.5,NaN]) assert.throws(()=>study(sample,k));
for(const t of [0,1,-.3,NaN]) assert.throws(()=>study(sample,4,t));
assert.equal(study(sample,1,.99).crossings.absolute.status,"above budget");
assert.equal(study([[1,2],[2,1]]).crossings.absolute.status,"unreachable");
assert.equal(study([[2,2],[2,2]]).crossings.absolute.status,"undefined");
assert.deepEqual(parseMatrix('\n1\t2\n3\t4\n'),[[1,2],[3,4]]);
console.log("Validation, degenerate ratios and budget statuses passed.");
