import assert from 'node:assert/strict';
import {sheet,exportSVG} from '../sheet.mjs';
const fixture={width:7.0007,depth:69,height:47,thickness:4,kerf:1,fingers:7};
const plan=sheet(fixture);
const svg=exportSVG(plan);
let count=0;
const minima=[];
for(const m of svg.matchAll(/<path id="([^"]+)" d="([^"]+)"/g)){
  const points=m[2].match(/[ML][^MLZ]+/g).map(v=>v.slice(1).trim().split(' ').map(Number));
  const face=plan.panels.find(p=>p.name.toLowerCase()===m[1]);
  assert.deepEqual(points,face.cut.map(([x,y])=>[x+face.dx,y+face.dy]));
  const lengths=points.map(([x,y],i)=>{
    const [nx,ny]=points[(i+1)%points.length];
    return Math.hypot(Math.fround(nx)-Math.fround(x),Math.fround(ny)-Math.fround(y));
  });
  assert.ok(lengths.every(length=>length>0));
  minima.push(Math.min(...lengths)); count+=points.length;
}
assert.throws(()=>sheet({...fixture,width:7.0000000000001}),/too narrow/);
console.log(JSON.stringify({roundTripVertices:count,duplicateVertices:0,minFloat32EdgeMm:Math.min(...minima),unresolvedDesignRejected:true}));
