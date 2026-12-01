const assert = require('node:assert/strict');
const engine = require('../engine.js');
const campaign = require('../campaign.js');

// An independent oracle uses positional coefficients and complete permutations.
// It never propagates a carry or calls the column solver.
function exhaustive(p) {
  const symbols = [...new Set(p.a+p.b+p.sum)];
  const weight = Object.fromEntries(symbols.map(s => [s,0]));
  for (const [word,sign] of [[p.a,1],[p.b,1],[p.sum,-1]]) {
    [...word].reverse().forEach((s,i) => { weight[s] += sign*p.base**i; });
  }
  const nonzero = new Set([p.a,p.b,p.sum].filter(w => w.length>1).map(w => w[0]));
  let count=0;
  function permute(i,mask,total) {
    if(i===symbols.length) { if(total===0) count++; return; }
    const s = symbols[i];
    for(let d=nonzero.has(s)?1:0;d<p.base;d++) {
      if(!(mask & (1<<d))) permute(i+1, mask|(1<<d), total+d*weight[s]);
    }
  }
  permute(0,0,0);
  return count;
}
let micro=0;
for(let base=2;base<=5;base++) for(const a of ['A','B','AA','AB','BA'])
  for(const b of ['A','B','AB','BA']) for(const sum of ['A','B','AB','BA','CC','ABC']) {
    const p={base,a,b,sum};
    assert.equal(engine.solve(p).length, exhaustive(p), JSON.stringify(p));
    micro++;
  }
const chambers = campaign.map(p => {
  const found=engine.solve(p);
  assert.equal(found.length,1);
  assert.equal(exhaustive(p),1);
  assert.ok(engine.isSolved(p,found[0]));
  return {name:p.title,base:p.base,equation:p.a+' + '+p.b+' = '+p.sum,columnSearch:found.length,permutationOracle:1};
});
console.log(JSON.stringify({microcasesCompared:micro,chambers},null,2));
