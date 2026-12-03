const assert=require('node:assert/strict');
const {assess,target,tolerance}=require('../calibration.js');
const checks=[[50,50,100,'pass'],[49.75,50.25,100,'pass'],[49.74,50.26,100,'unequal'],[48,48,100,'adjust',104.2],[48,48,96,'adjust',100],[51,51,100,'adjust',98],[49,51,100,'unequal'],[47.9,48.1,95,'adjust',99],[0,50,100,'invalid'],[50,NaN,100,'invalid'],[50,50,0,'invalid'],[.1,.1,100,'range'],[100,100,0.13,'precision']];
for(const [x,y,c,s,v]of checks){
 const res=assess(x,y,c);assert.equal(res.state,s,JSON.stringify([x,y,c,res]));
 if(v!==undefined)assert.equal(res.percent,v);
}
let adjustments=0,unequal=0;
for(const x of [25,40,47,49.2,49.74,49.75,50,50.26,50.9,52,65,90,100])
 for(const y of [25,40,47,48.6,49.4,49.79,50.11,50.5,51.08,52,65,90,100])
  for(const c of [50,96,100,137.5,150]) {
   const result=assess(x,y,c);
   if(result.state==='adjust'){
    const a=x*result.percent/c,b=y*result.percent/c;
    assert.ok(Math.abs(a-target)<=tolerance+1e-9&&Math.abs(b-target)<=tolerance+1e-9);
    adjustments++;
   }else if(result.state==='unequal'){
    // Independent impossibility bound: two allowed lengths can have at most this ratio.
    assert.ok(Math.max(x,y)/Math.min(x,y)>(target+tolerance)/(target-tolerance));
    unequal++;
   }
  }
console.log(JSON.stringify({cases:checks,checked_proposals:adjustments,proven_nonuniform:unequal},null,2));
