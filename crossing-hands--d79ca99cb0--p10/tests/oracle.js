"use strict";
const assert = require("node:assert/strict");
const {crossings} = require("../engine.js");
let cases = 0, doubles = 0, endpoints = 0;
for (let a=0; a<12; a++) for(let b=0; b<12; b++)
  for(let cw=1; cw<=10; cw++) for(let ccw=1; ccw<=10; ccw++) {
    // Integer positions on a dial scaled by total velocity. Walk each substep.
    const n=cw+ccw, expected=[];
    for(let tick=1;tick<=n;tick++) {
      const p=((a*n+cw*tick)%(12*n)+12*n)%(12*n);
      const q=((b*n-ccw*tick)%(12*n)+12*n)%(12*n);
      if (p===q) expected.push({time:tick/n,angle:p/n});
    }
    const actual = crossings(a,b,cw,ccw);
    assert.equal(actual.length,expected.length);
    actual.forEach((e,i) => {
      assert.equal(e.time,expected[i].time);
      assert.ok(Math.abs(e.angle-expected[i].angle) < 1e-10);
    });
    cases++; doubles += actual.length>1; endpoints += actual.at(-1)?.time===1;
  }
console.log({cases,doubles,endpoints,oracle:"PASS"});
