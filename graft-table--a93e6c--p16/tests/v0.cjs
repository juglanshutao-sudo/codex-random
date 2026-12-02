// 3×3 scratch model: can the same straight cutting fit or fail after a quarter-turn?
const assert = require('node:assert/strict');
const root = {row:1,col:1,ports:'NESW'};
const cases = [
  {row:0,col:1,ports:'SW',fit:true}, {row:0,col:1,ports:'EW',fit:false},
  {row:0,col:0,ports:'ES',fit:false}, {row:1,col:2,ports:'NW',fit:true},
  {row:1,col:2,ports:'EW',fit:false}
];
function fits(c) {
  const neighbors = [[-1,0,'N','S'],[0,1,'E','W'],[1,0,'S','N'],[0,-1,'W','E']];
  let joins = false;
  for (const [dr,dc,port,back] of neighbors) {
    if (!c.ports.includes(port)) continue;
    const r = c.row+dr, col = c.col+dc;
    if (r<0 || col<0 || r>2 || col>2) return false;
    if (r===root.row && col===root.col && root.ports.includes(back)) joins=true;
  }
  return joins;
}
for(const c of cases) assert.equal(fits(c),c.fit);
console.log('V0: 5/5 hand-labelled branch placements; turning NW to EW at the east edge loses the move.');
