const assert = require('node:assert/strict');
const E = require('../engine.js');

// The final block can sit inside its immediate support while overturning the foot.
const lowerFailure = [
  { x: -2, w: 12, m: 1, bias: 0 },
  { x: 3, w: 10, m: 4, bias: 0 }
];
const c = E.contacts(lowerFailure);
assert.equal(c[0].stable, false);
assert.equal(c[1].stable, true);
assert.equal(c[0].center, 2);
// A neutral contact needs positive width; an exact torque tie is accepted.
assert.equal(E.contacts([{ x: 0, w: 10, m: 4, bias: 0 }])[0].stable, true);
assert.equal(E.contacts([{ x: 5, w: 10, m: 1, bias: -5 }])[0].stable, false);
console.log('core: lower failure, neutral edge, and point contact pass');

const demos = [
 [[0,16,-1],[1,4,-1]],
 [[0,10,-1],[2,16,-1],[0,8,-1]],
 [[1,10,-1],[1,18,-1],[2,-10,-1],[2,20,-1]]
];
for (const [site,moves] of demos.entries()){
 let s=E.first(site);
 for(const m of moves){
   const prior=JSON.stringify(s);
   s=E.place(s,m);
   assert.notEqual(prior,JSON.stringify(s));
   assert.ok(E.contacts(s.blocks).every(r=>r.stable));
   assert.deepEqual(E.replay(E.record(s)),s);
 }
 assert.equal(s.status,'won');
 assert.throws(()=>E.place(s,[0,0,-1]));
 console.log(E.sites[site].name,s.best+' cm',s.moves.length+' lifts',JSON.stringify(s.moves));
}
const opening=E.first();
assert.equal(E.inspect(opening,[0,16,-1]).stable,true);
assert.equal(E.inspect(opening,[0,16,1]).stable,false);
let centered=opening;
for(let i=0;i<E.sites[0].limit;i++) centered=E.place(centered,[0,0,-1]);
assert.equal(centered.status,'out');
const failure=E.place(opening,[0,24,1]);
assert.equal(failure.status,'tipped');
assert.equal(failure.best,opening.best);
assert.deepEqual(E.replay(E.record(failure)),failure);
assert.throws(()=>E.replay({...E.record(failure),moves:[...failure.moves,[0,0,-1]]}));
for(const bad of [[3,0,1],[0,21,1],[0,-22,-1],[0,0,0],null]) assert.throws(()=>E.inspect(opening,bad));
for(const bad of [null,{v:2},{v:1,site:3,seed:0,moves:[]},{v:1,site:0,seed:null,moves:[]},{v:1,site:0,seed:0,moves:Array(6).fill([0,0,1])}]) assert.throws(()=>E.replay(bad));
// Independent, quadratic oracle accumulates gravity torques about each endpoint.
// Its validity comparisons use no division and do not call the model's helper.
let rng=179;
function pick(n){rng=(Math.imul(1103515245,rng)+12345)>>>0;return (rng>>>8)%n;}
let joints=0;
for(let sample=0;sample<2000;sample++){
 const stack=Array.from({length:1+pick(8)},()=>({x:pick(71)-40,w:2*(1+pick(24)),m:1+pick(14),bias:pick(11)-5}));
 const run=E.contacts(stack);
 for(let j=0;j<stack.length;j++){
   const above=stack.slice(j),block=stack[j],under=stack[j-1],clip=[block.x-block.w/2,block.x+block.w/2];
   if(under){clip[0]=Math.max(clip[0],under.x-under.w/2);clip[1]=Math.min(clip[1],under.x+under.w/2);}else clip[1]=Math.min(0,clip[1]);
   let leftTorque=0,rightTorque=0,load=0;
   for(const b of above){
     load+=b.m;leftTorque+=b.m*(b.x+b.bias-clip[0]);rightTorque+=b.m*(clip[1]-b.x-b.bias);
   }
   assert.equal(run[j].stable,clip[0]<clip[1]&&leftTorque>=0&&rightTorque>=0);
   assert.equal(run[j].mass,load);
   assert.ok(Math.abs(run[j].margin-Math.min(leftTorque,rightTorque)/load)<1e-12);
   joints++;
 }
}
console.log(joints+' joints in 2000 arbitrary stacks match both independent endpoint torques');
console.log('ballast direction, exhausted budget, invalid replay, terminal lock, failed scoring and replay passed');
const study={v:1,site:0,seed:117,moves:[[0,6,-1],[2,10,1]]};
let last=E.replay(study);
const drop=E.contacts(last.blocks);
assert.equal(drop.at(-1).stable,true);
assert.equal(drop.at(-1).margin,0);
assert.equal(drop[3].stable,false);
assert.equal(drop[3].right*drop[3].mass-drop[3].moment,-8);
const reversed=E.place(E.replay(study,1),[2,10,-1]);
assert.equal(reversed.status,'playing');
assert.equal(E.points(E.replay({v:1,site:0,seed:117,moves:demos[0]})),78);
const csv=E.forceCSV(study).trim().split('\n');
assert.equal(csv.length,10);
const columns=csv[0].split(',');
const observed=Object.fromEntries(csv.at(-2).split(',').map((value,i)=>[columns[i],value]));
assert.equal(observed.joint,'J3');assert.equal(observed.right_torque_kg_cm,'-8');assert.equal(observed.status,'tipped');assert.equal(observed.joint_stable,'false');
console.log('counterfactual flip rescues J3 while J4 is neutral; original nine contact rows and 78-point winning score verified');
