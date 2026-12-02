/* Can terminal and recursive cells tile the same integer lattice without overlaps? */
const assert = require('node:assert/strict');
function expand(symbol, depth, x, y, size, cells) {
  if (symbol === 'a' || depth === 0) { cells.push([x, y, size]); return; }
  const half = size / 2;
  [...'aaAA'].forEach((child, i) => expand(child, depth-1, x+(i%2)*half,
    y+Math.floor(i/2)*half, half, cells));
}
for (let depth=0; depth<=4; depth++) {
  const side=2**depth, cells=[], covered=new Set();
  expand('A',depth,0,0,side,cells);
  for (const [x,y,s] of cells) for(let i=x;i<x+s;i++) for(let j=y;j<y+s;j++) {
    const k=i+','+j; assert(!covered.has(k)); covered.add(k);
  }
  assert.equal(covered.size, side*side);
  console.log('depth',depth,'leaves',cells.length,'covered',covered.size,'/',side*side);
}
