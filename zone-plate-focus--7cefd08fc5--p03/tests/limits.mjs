import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {run} from "../optics.mjs";
const base=JSON.parse(readFileSync(new URL("../examples/odd16.json", import.meta.url)));
for(const patch of [
  {mask:""},{mask:"1012"},{mask:"1".repeat(129)},{probeNm:NaN},
  {startMm:0},{endMm:75},{points:3.2},{points:4098},{probeMm:Infinity}
]) assert.throws(()=>run({...base,...patch}),RangeError);
const dark = run({...base,mask:"0"});
assert.equal(dark.max,0);
assert.equal(dark.brightest.length,0);
const near = run({...base, mask:"1", focalMm:0.1, probeMm:2000,designNm:100,probeNm:2000});
const target=4*Math.sin(Math.PI*2.5e-6/2)**2;
assert.ok(Math.abs(near.probe.intensity-target)/target<1e-12);
const max=run({...base,mask:"10".repeat(64),points:4097});
assert.equal(max.samples.length,4097);
assert.equal(max.probe.intensity,16384);
console.log("9 invalid settings, fully dark, far weak field, maximum-size scan passed");
