const assert=require("node:assert/strict");
const E=require("../engine.js");
const {createHash}=require("node:crypto");
const domain=(x,y)=>x>=0&&x<=100&&y>=0&&y<=100;
const flat=E.trace(()=>[1,0],[50,45],4,new E.Grid(4),domain);
assert(flat[0][0]<2&&flat.at(-1)[0]>98&&flat.every(p=>p[1]===45&&domain(...p)));
assert.equal(E.step(()=>[0,0],[0,0],2),null);
let p=[60,50]; const circle=(x,y)=>[-(y-50),x-50];
for(let i=0;i<315;i++) p=E.step(circle,p,.2);
const err=Math.abs(Math.hypot(p[0]-50,p[1]-50)-10);
assert(err<.001);
const g=new E.Grid(3);g.add([-3.1,4],7);
assert(g.near([-2.9,4],.3));assert(!g.near([-2.9,4],.1));assert(!g.near([-2.9,4],.3,t=>t===7));
for(const bad of [{seed:-1},{spacing:2},{field:'constructor'},{field:['shear']},{ink:['pine']},{ink:null},{version:2}])
  assert.throws(()=>E.edition({...E.initial,...bad}));
const hash=x=>createHash('sha256').update(JSON.stringify(x)).digest('hex');
const a=E.generate(E.initial), digest=hash(a);
assert.equal(hash(E.generate(E.initial)),digest);
assert.notEqual(hash(E.generate({...E.initial,seed:43})),digest);
const used=new E.Grid(5);
let points=0;
for(const path of a) {
  for(const q of path.points) {assert(E.inside(...q));assert(!used.near(q,3.99999));}
  for(const q of path.points) used.add(q);
  points+=path.points.length;
}
console.log(JSON.stringify({straightEndpoints:[flat[0],flat.at(-1)],circleRadialError:err,paths:a.length,points,minimumSampleGap:4,seed42:digest},null,2));
