"use strict";
const assert = require("node:assert/strict");
const o = require("./optics.js");
const intercept = (light, object, depth) => {
  const slope = (object - light) / depth;
  return object + slope * (100 - depth);
};
for (const z of [48, 70, 93]) for (const lamp of [-130,0,160]) {
  for (const x of [-22, 0, 45]) assert.ok(Math.abs(o.offset(lamp,x,z)-intercept(lamp,x,z)) < 1e-9);
}
console.log("27 ray intersections verified independently; z=50, light=-40, object=15 projects to", o.projection(-40,15,50));
assert.deepEqual(o.palette[0], [241,228,227]);
assert.deepEqual(o.palette[7], [29,22,36]);
for(let mask=0;mask<8;mask++) {
  const doubled = mask | mask;
  assert.deepEqual(o.palette[mask],o.palette[doubled]);
  console.log("blocked RGB bits",mask.toString(2).padStart(3,"0"),"screen sRGB",o.palette[mask].join(","));
}
