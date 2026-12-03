const assert = require('node:assert/strict');
const g = require('../geometry.js');
let positions = 0;
for (let n = 1; n <= 12; n++) {
  const totalWidth = n * 7 + (n - 1) * 2;
  for (let i = 0; i < n; i++) {
    for (let y = 0; y < 9; y++) {
      for (let x = 0; x < 7; x++) {
        const [j,u,v] = g.locate(n,true,i,x,y);
        assert.deepEqual(g.locate(n,true,j,u,v),[i,x,y]);
        assert.equal(j*9+u,totalWidth-1-(i*9+x));
        assert.equal(v,8-y);
        positions++;
      }
    }
  }
}
console.log(JSON.stringify({lengths:[1,12],positions,wholePlateDisagreements:0,
  oddCenterCorner:g.opposite(3,1,0,0),nonPalindromeFirstCorner:g.opposite(4,0,0,0)},null,2));
