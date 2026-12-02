const assert = require('node:assert/strict');
// A hand-drawn seam-crossing motif in an 8 × 3 cylindrical chart.
const width = 8;
const rows = [[0,3,3,4,4,3,3,0],[1,1,3,4,4,3,1,1],[0,3,3,4,4,3,3,0]];
const target = rows.flat();
const wax = target.map(() => false);
const shell = target.map(() => 0);
const counts = [];
for (let layer=0; layer<4; layer++) {
  let added=0;
  target.forEach((color,i) => {
    if (color === layer) { wax[i]=true; added++; }
    if (!wax[i]) shell[i]=layer+1;
  });
  counts.push(added);
}
assert.deepEqual(shell,target);
assert.deepEqual(counts,[4,4,0,10]);
assert(rows.every(row => row[0] === row[width-1]));
console.log(JSON.stringify({trials:1,width,rows:3,newWaxCounts:counts,equalPixels:24,seamPairs:3,emptyLayer:2},null,2));
