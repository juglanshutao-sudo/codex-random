const assert = require('node:assert/strict');
const e = require('../engine.js');
const drop = (r, ink) => ({kind:'drop', x:0,y:0,r,ink});
const ops = e.compile([drop(3,1), drop(4,2)]);
const readings = [0,3.999,4,4.001,4.999,5.001].map(x=>[x,e.pigment(x,0,ops,0)]);
assert.deepEqual(readings.map(p=>p[1]), [2,2,2,1,1,0]);
assert.equal(e.pigment(0,0,e.compile([drop(0,2)]),0),0);
const [comb] = e.compile([{kind:'comb',angle:31,offset:2,pitch:8,travel:17}]);
let maxError = 0, halfPitchShift = 0;
for (let x=-16;x<=16;x+=2) for (let y=-6;y<=6;y++) {
  const d=e.shear(x,y,comb), xx=x+d*comb.c, yy=y+d*comb.s;
  const [a,b]=e.undoComb(xx,yy,comb);
  maxError=Math.max(maxError,Math.hypot(x-a,y-b));
  const [c,f]=e.undoComb(xx,yy,{...comb,offset:6});
  halfPitchShift=Math.max(halfPitchShift,Math.hypot(x-c,y-f));
}
assert.ok(maxError<1e-10);
assert.ok(halfPitchShift>12);
console.log(JSON.stringify({readings, maxError, halfPitchShift}, null, 2));
