"use strict";
const assert=require("node:assert/strict"), lock=require("../src/lock");
const expected=[
  ["LRE",65,85,98,80,120,"○","T"],["LRW",85,65,52,70,130,"△","K"],
  ["RLE",65,85,98,80,20,"△","K"],["RLW",85,65,52,70,30,"○",null]
];
const rows=lock.candidates();
assert.deepEqual(rows.map(r=>[r.key,r.entry,r.exit,r.tipX,r.windowX,r.original[0],r.window,r.conflict]),expected);
const selected=(o,stage)=>lock.candidates(o,stage).filter(r=>!r.conflict).map(r=>r.key);
assert.deepEqual(selected(lock.observation,1),["LRE","RLW"]);
for(const r of rows)assert.deepEqual(selected({window:r.window,tip:r.tip},2),[r.key]);
assert.deepEqual(selected({window:"×",tip:"E"},2),[]);
const {slotY,width,windowSize}=lock.stock;
assert.equal(slotY[1]-slotY[0]-width,2);
assert.equal((width-windowSize)/2,2);
console.log(JSON.stringify({routes:rows,otherWitnesses:rows.map(r=>({observed:[r.window,r.tip],solutions:selected({window:r.window,tip:r.tip},2)})),slotClearanceMM:2,windowSideMarginMM:2},null,2));
