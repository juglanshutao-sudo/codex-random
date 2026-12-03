import fs from 'node:fs';
import assert from 'node:assert/strict';
import {shape,sweep} from './model.mjs';

const square=JSON.parse(fs.readFileSync(new URL('./examples/square.json',import.meta.url)));
const padded=square.map(r=>({...r,family:' '+r.family+' '}));
const canonical=sweep(square,'Diagonal');
for(const name of ['Diagonal',' Diagonal ']) assert.deepEqual(sweep(padded,name),canonical);
const axes=[0,90,180,270].map((angle,i)=>({angle,energy:1,family:i%2?'Y':' X '}));
for(const name of ['X',' X ']) {
  const {points}=sweep(axes,name,.5,1.5,2);
  assert.deepEqual(points.map(p=>[p.area,p.selectedLength]),[[2,4],[4,4],[6,4]]);
}
let rectError=0;
for(let k=0;k<24;k++) for(const scale of [1e-35,1,1e35]){
  const a=(1+k/7)*scale,b=(2+k/13)*scale;
  const rows=Array.from({length:4},(_,i)=>({angle:7.3*k+i*90,energy:i%2?b:a,family:'R'}));
  const s=shape(rows);
  rectError=Math.max(rectError,Math.abs(s.area/(4*a*b)-1),Math.abs(s.perimeter/(4*(a+b))-1));
}
let polyError=0;
for(let m=3;m<=64;m++) for (const h of [1e-90,1,1e90]){
  const rows=Array.from({length:m},(_,i)=>{
    const angle=19+360*i/m, t=angle*Math.PI/180;
    return {angle,energy:h*(1+.17*Math.cos(t)-.21*Math.sin(t)),family:'P'};
  });
  const s=shape(rows),k=m*Math.tan(Math.PI/m);
  assert.equal(s.active.length,m);
  polyError=Math.max(polyError,Math.abs(s.area/(k*h*h)-1),Math.abs(s.perimeter/(2*k*h)-1));
}
assert.ok(Math.max(rectError,polyError)<1e-12);
console.log(JSON.stringify({label_queries:4,rectangle_cases:72,polygon_cases:186,rectError,polyError},null,2));
const duplicates=[...square.slice(0,4).map(r=>({...r,family:'Fixed'})),
  {angle:0,energy:1,family:'Varied'}];
let scan=sweep(duplicates,'Varied',.5,1.5,2);
assert.equal(scan.brackets.length,1);
assert.ok(Math.abs(scan.brackets[0].value-1)<1e-12);
assert.ok(scan.brackets[0].from.includes('4') && !scan.brackets[0].to.includes('4'));
scan=sweep(square.map(r=>({...r,family:'All'})),'All',.2,2.5,2);
assert.deepEqual(scan.brackets,[]);
scan=sweep(square,'Diagonal',Math.SQRT2,2,2);
assert.equal(scan.brackets.length,0);
scan=sweep(square,'Diagonal',.9,Math.SQRT2,2);
assert.equal(scan.brackets.length,0);
assert.notEqual(scan.endpointStates.high,scan.endpointStates.highInterior);
console.log('Parallel ownership swap, uniform scaling, end-only contacts passed.');
