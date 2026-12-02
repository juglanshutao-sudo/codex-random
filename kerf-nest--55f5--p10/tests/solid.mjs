import assert from 'node:assert/strict';
import {design,offset} from '../joints.mjs';
function contains(poly,x,y) {
  let inside=false;
  for(let i=0,j=poly.length-1;i<poly.length;j=i++) {
    const [a,b]=poly[i], [c,d]=poly[j];
    if((b>y)!==(d>y) && x<(c-a)*(y-b)/(d-b)+a) inside=!inside;
  }
  return inside;
}
function area(p) {
  return p.reduce((s,[x,y],i)=>{const [a,b]=p[(i+1)%p.length];return s+x*b-a*y;},0)/2;
}
let samples=0;
for(const [dims,t,k,f] of [[[70,40,30],3,.2,3],[[95,66,41],2.7,.14,7],[[18,18,18],1.5,0,9]]) {
  const [width,depth,height]=dims;
  const panels=design({width,depth,height,thickness:t,kerf:k,fingers:f});
  const planes=dims.map(l=>[0,...Array.from({length:f+1},(_,i)=>t+l*i/f),l+2*t]);
  const centres=planes.map(s=>s.slice(1).map((v,i)=>(v+s[i])/2));
  const outer=dims.map(l=>l+2*t);
  for(const x of centres[0])for(const y of centres[1])for(const z of centres[2]){
    const xyz=[x,y,z];
    const shell=xyz.some((v,i)=>v<t || v>outer[i]-t);
    const count=panels.filter(p=>(p.high?xyz[p.axis]>outer[p.axis]-t:xyz[p.axis]<t) &&
         contains(p.nominal,xyz[p.uAxis],xyz[p.vAxis])).length;
    assert.equal(count,Number(shell),JSON.stringify(xyz));samples++;
  }
  const sum=panels.reduce((s,p)=>s+area(p.nominal)*t,0);
  assert.ok(Math.abs(sum-outer.reduce((a,b)=>a*b)+width*depth*height)<1e-6);
  for(const p of panels){
    const back=offset(p.cut,-k/2);
    for(let i=0;i<back.length;i++)for(const axis of [0,1])
      assert.ok(Math.abs(back[i][axis]-p.nominal[i][axis])<1e-10);
  }
}
console.log(JSON.stringify({designs:3,panels:18,solidCells:samples,multiplyFilled:0,missing:0,kerfRoundTrip:true}));
