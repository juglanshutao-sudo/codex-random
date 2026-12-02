const assert=require('node:assert/strict'), G=require('../engine.js');
const poses=new Map([[G.initialPose.join(''),G.initialPose]]);
for(const p of poses.values())for(const d of 'NESW'){const q=G.rotate(p,d);poses.set(q.join(''),q);}
assert.equal(poses.size,24);
const plate={start:[0,0],map:['.r...','.....'],goals:[{x:0,y:1,face:3,color:'r'}],limit:12};
const one=G.walk(plate,'E');assert.equal(one.pose[1],3);assert.equal(one.ink,'..r...');
const result=G.solve(plate);assert.ok(result);assert.equal(G.solve(plate,result.length-1),null);
console.log(JSON.stringify({orientations:poses.size,firstRoll:one,witness:result},null,2));
