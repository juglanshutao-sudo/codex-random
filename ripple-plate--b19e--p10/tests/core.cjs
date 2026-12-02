const assert = require('node:assert/strict');
const R = require('../engine.js');
const r = R.validate(R.studies[0]);
const close = (a,b) => assert.ok(Math.abs(a-b) < 1e-9, [a,b].join(' vs '));
r.sources = [{x:40,y:50,phase:0},{x:110,y:50,phase:180}];
for (let y=0; y<=100; y+=2) R.coefficients(r,75,y).forEach(v => close(v,0));
r.sources[1].phase = 0;
for (const x of [1,17,40,62,74]) {
  const a = R.coefficients(r,x,39), b = R.coefficients(r,150-x,39);
  close(a[0],b[0]); close(a[1],b[1]);
}
for (const study of R.studies) {
  assert.deepEqual(R.validate(JSON.parse(JSON.stringify(study))),study);
  for (let i=0; i<180; i++) {
    const x=i*73%151,y=i*41%101,t=i*13*Math.PI/180;
    const expected = study.sources.reduce((sum,s) => sum + Math.cos(
      2*Math.PI*Math.hypot(x-s.x,y-s.y)/study.wavelength + s.phase*Math.PI/180 - t
    ),0) / study.sources.length;
    const [re,im] = R.coefficients(study,x,y);
    close(re*Math.cos(t) + im*Math.sin(t), expected);
  }
}
for (const bad of [{sources:[]},{sources:[null]},{angle:NaN},{ink:'toString'},{wavelength:0},{version:2},{ink:['moss']}])
  assert.throws(() => R.validate({...r,...bad}));
console.log('passed: 51 anti-phase nodes, 5 mirror pairs, 540 independent direct sums, 3 recipe round trips, 7 malformed inputs');
