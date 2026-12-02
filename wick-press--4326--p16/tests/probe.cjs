"use strict";
const assert = require("node:assert/strict");
const { feedback, codes } = require("../engine.js");
// Independent oracle: remove exact pairs, then consume unmatched symbols one by one.
function consume(a,b) {
  const left=[],right=[];
  let exact=0,elsewhere=0;
  for(let i=0;i<4;i++) {
    if(a[i]===b[i]) exact++;
    else { left.push(a[i]); right.push(b[i]); }
  }
  for(const symbol of right) {
    const at=left.indexOf(symbol);
    if(at>=0) {left.splice(at,1);elsewhere++;}
  }
  return exact*5+elsewhere;
}
const full=process.argv.includes("--full");
const small=full?codes:codes.filter(s=>/^[123]+$/.test(s));
let pairs=0;
for(const a of small) for(const b of small) {
  assert.equal(feedback(a,b),consume(a,b));
  pairs++;
}
assert.equal(feedback("2532","3523"),7);
assert.equal(feedback("1122","1111"),10);
assert.equal(feedback("1122","2211"),4);
console.log(pairs+" 个"+(full?"六色":"三色")+"四位有序对与逐珠划销法一致。论文重复色样例精确 1、异位 2。");
