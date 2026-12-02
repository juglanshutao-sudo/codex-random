'use strict';
const assert=require('node:assert/strict');
const R=require('../engine.js');
const control=R.createSheet('valve',0,101,101,()=>0);
control.tooth.fill(255); // one controlled, fully gripping tooth on a flat substrate
R.dab(control,[500,500,500],40);
assert.equal(control.ink[50*101+50],333);
R.dab(control,[500,500,500],40);
assert.equal(control.ink[50*101+50],665);
const w=241,h=161, period=32;
function run(p,reverse){
  const s=R.createSheet('valve',213,w,h,(x)=>.42+.31*Math.sin(2*Math.PI*x/period));
  for(let row=1;row<=9;row++){
    const y=row*100,a=[80,y,p],b=[920,y,p];
    R.applyStroke(s,{width:46,points:reverse?[b,a]:[a,b]});
  }
  const buckets={rising:[],falling:[]}, profile=[];
  for(let x=64;x<184;x++){
    let sum=0;for(let y=32;y<h-32;y++)sum+=s.ink[y*w+x]/65535;
    const mean=sum/(h-64);profile.push(mean);
    const slope=Math.cos(2*Math.PI*x/period);
    if(slope>.75)buckets.rising.push(mean);
    if(slope<-.75)buckets.falling.push(mean);
  }
  const mean=xs=>xs.reduce((a,b)=>a+b)/xs.length;
  return {rising:mean(buckets.rising),falling:mean(buckets.falling),profile};
}
const output={flatCenterAfterOneDab:333,flatCenterAfterTwoDabs:665,period,profiles:[]};
for(const pressure of [250,600,900]){
  const forward=run(pressure,false),reverse=run(pressure,true);
  assert(forward.rising>reverse.rising && forward.falling<reverse.falling);
  output.profiles.push({pressure,forward,reverse});
}
for(let j=1;j<3;j++)assert(output.profiles[j].forward.rising>output.profiles[j-1].forward.rising);
if(process.argv.includes('--profile')) console.log(JSON.stringify(output));
else console.log(JSON.stringify({flatCenter:[333,665],profiles:output.profiles.map(({pressure,forward,reverse})=>({pressure,uphillForward:forward.rising,uphillReverse:reverse.rising,downhillForward:forward.falling,downhillReverse:reverse.falling}))},null,2));
