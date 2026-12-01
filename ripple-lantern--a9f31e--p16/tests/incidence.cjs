const assert=require('node:assert/strict');
const o=require('../optics.js');
// Count back-facing facets using the public height query and an independent cross product.
const state={...o.initial(),angle:50,strength:1,sources:Array.from({length:8},()=>({x:.5,y:.5}))};
const terms=o.waves(state),a=state.angle*Math.PI/180,h=1e-5;
let maximum=-Infinity,away=0;
for(let j=0;j<120;j++) for(let i=0;i<180;i++){
  const x=3*(i+.5)/180,y=2*(j+.5)/120;
  const dx=(o.sample(x+h,y,terms)[0]-o.sample(x-h,y,terms)[0])/(2*h);
  const dy=(o.sample(x,y+h,terms)[0]-o.sample(x,y-h,terms)[0])/(2*h);
  const dot=(-dx*Math.sin(a)-Math.cos(a))/Math.hypot(dx,dy,1);
  if(dot>0) away++;
  maximum=Math.max(maximum,dot);
}
assert.ok(away>4000 && maximum>.4);
console.log(JSON.stringify({grid:[180,120],seed:state.seed,angle:state.angle,stacked_sources:8,
  total:180*120,back_facing:away,max_dot:maximum,policy:"Equal incident flux per surface grid sample, including back-facing patches; no self-shadowing."},null,2));
