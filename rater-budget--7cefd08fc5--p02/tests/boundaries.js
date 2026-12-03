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
const fs = require("node:fs");
const path = require("node:path");
const {sensitivity,sensitivityCSV} = require("../model");
const mixed = parseMatrix(fs.readFileSync(path.join(__dirname,"../examples/mixed-scale.csv"),"utf8"));
const diagnostic=sensitivity(mixed,200,.8);
assert.equal(diagnostic.rows.length,6);
for(const [i,row] of diagnostic.rows.entries()){
  const subset=i===0 ? mixed : i<=3 ? mixed.map(scores=>scores.filter((_,j)=>j!==i-1)) :
    mixed.filter((_,j)=>j%2===i-4);
  if (i===4) {
    assert.throws(()=>study(subset),/Rescale/);
    assert.equal(row.relative.status,"outside numeric range");assert.equal(row.absolute.status,row.relative.status);
    assert.equal(row.raw,null);assert.match(row.reason,/spread/);
  } else {
    const direct=study(subset,200,.8);
    assert.deepEqual(row.relative,direct.crossings.relative);
    assert.deepEqual(row.absolute,direct.crossings.absolute);
    assert.deepEqual(row.raw,direct.raw);
  }
}
const columnCase=[[0,1e-101,1],[1e-101,0,2],[2e-101,1e-101,4],[0,0,3]];
const columnReport=sensitivity(columnCase);
assert.equal(columnReport.rows[3].relative.status,"outside numeric range");
assert.equal(columnReport.rows.filter(x=>x.reason).length,1);
assert.deepEqual(columnReport.rows[1].absolute,study(columnCase.map(row=>row.slice(1))).crossings.absolute);
assert.ok(sensitivityCSV(diagnostic).includes(",reason\n"));
assert.ok(!sensitivityCSV(sensitivity(sample)).includes(",reason\n"));
console.log("Partial row-split and omitted-column failures isolated; unaffected scenarios match full refits.");
for(const text of ["1","1.000000000000000001","0e-8","1e-401","0."+"1".repeat(255)])
  assert.throws(()=>study(sample,4,text));
for(const text of [".99999999999999999999","1e-400","0.8","8e-1"])
  assert.equal(study(sample,4,study(sample,4,text).targetDecimal).targetDecimal,study(sample,4,text).targetDecimal);
console.log("Exact decimal domain, length and exponent bounds passed.");
