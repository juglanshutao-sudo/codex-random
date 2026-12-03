const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const {prepare, rakeShift, pigment, renderRows} = require("../engine.js");
const drop = (r,color) => prepare({type:"drop",x:450,y:300,radius:r,color});
const a = drop(70,"#203c4b"), b = drop(30,"#cf663f");
const r = Math.hypot(70,30);
assert.equal(pigment([a,b],450,300),b.rgb);
assert.equal(pigment([a,b],450+30.001,300),a.rgb);
assert.equal(pigment([a,b],450+r-0.001,300),a.rgb);
assert.equal(pigment([a,b],450+r+0.001,300),0xf2e5c8);
const rake = prepare({type:"comb",x:140,y:130,endX:345,endY:350,teeth:5,pitch:36});
let error=0;
for (let x=10;x<900;x+=13) for(let y=10;y<600;y+=13) {
  const offset=(x-rake.x)*-rake.uy+(y-rake.y)*rake.ux;
  const shift=rakeShift(rake,offset);
  const xx=x+rake.ux*shift, yy=y+rake.uy*shift;
  const reverse=rakeShift(rake,(xx-rake.x)*-rake.uy+(yy-rake.y)*rake.ux);
  error=Math.max(error,Math.hypot(xx-reverse*rake.ux-x,yy-reverse*rake.uy-y));
  assert.equal(pigment([a,b,rake],xx,yy),pigment([a,b],x,y));
}
assert.ok(error<1e-10);
const buffer = new Uint8ClampedArray(192*128*4);
renderRows([a,b,rake],192,128,buffer,0,128);
const hash=crypto.createHash("sha256").update(buffer).digest("hex");
console.log(JSON.stringify({inputs:"70 and 30 concentric, then oblique 5-tooth comb",outerRadius:r,radialAreaDifference:Math.PI*(r*r-30*30)-Math.PI*70*70,combRoundTripMax:error,rgba192x128:hash},null,2));
