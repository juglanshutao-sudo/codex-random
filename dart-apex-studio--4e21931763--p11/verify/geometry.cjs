const assert=require('node:assert/strict');
const g=require('../geometry.js');
const clone=()=>structuredClone(g.sample);
function rejected(m,re){assert.throws(()=>g.solve(m),re);}
const hand={format:"dart-apex/1",unit:"mm",name:"纸板三角算例",apex:[0,0],start:[-12,35],
  seams:[{name:"底边",points:[[-40,35]]},{name:"左边",points:[[-40,-40]]},{name:"肩",points:[[40,-40]]},{name:"侧缝",points:[[40,35]]},{name:"右底边",points:[[12,35]]}],target:{edge:3,t:40/75},backoff:6};
const h=g.solve(hand);
assert.ok(Math.abs(h.width-2*40*12/37)<1e-9);
assert.ok(Math.abs(Math.abs(h.rot)-2*Math.atan2(12,35))<1e-12);
const m=clone(),r=g.solve(m);
for(const s of [hand,m]) {
 const x=g.solve(s);
 assert.ok(g.dist(g.rotate(x.t2,x.o,-x.rot),x.t)<1e-9);
 assert.ok(g.dist(g.rotate(x.a,x.o,x.rot),x.b)<1e-9);
 x.moving.forEach((c,i)=>c.forEach((p,j)=>assert.ok(g.dist(p,g.rotate(x.moved[i][j],x.o,-x.rot))<1e-9)));
 assert.ok(Math.abs(g.dist(x.tip,x.o)-s.backoff)<1e-9);
}
const trans=p=>g.rotate(p,[0,0],Math.PI/2);
const across={...hand,apex:trans(hand.apex),start:trans(hand.start),seams:hand.seams.map(s=>({...s,points:s.points.map(trans)}))};
assert.ok(Math.abs(g.solve(across).rot-h.rot)<1e-10);
let bad=clone();bad.backoff=999;rejected(bad,/退省尖/);
bad=clone();bad.apex=[999,999];rejected(bad,/内部/);
bad=clone();bad.seams[3].points=[[195,430]];rejected(bad,/自交|相等/);
bad=clone();bad.target={edge:6,t:1};rejected(bad,/切口/);
bad=structuredClone(hand);bad.seams.splice(3,1,{name:"顶",points:[[40,-5]]},{name:"内凹一",points:[[15,-5]]},{name:"凹口底",points:[[15,8]]},{name:"内凹二",points:[[40,8]]},{name:"侧",points:[[40,35]]});bad.target={edge:7,t:.1};
bad.seams[5].points=[[15,3]];bad.seams[6].points=[[40,3]];bad.target={edge:7,t:.03};
rejected(bad,/多个交点/);
console.log(JSON.stringify({hand_angle_deg:h.rot*180/Math.PI,hand_width_mm:h.width,expected_width_mm:960/37,default_angle_deg:r.rot*180/Math.PI,default_width_mm:r.width,checks:"inverse all controls, old seam closure, stop distance, branch cut, self-intersection / bounds / concave ambiguous ray / invalid setback"},null,2));
