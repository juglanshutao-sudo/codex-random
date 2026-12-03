const assert=require('node:assert/strict');
const g=require('../geometry.js');
const minTol=1e-8;
const point=(c,t)=>g.split(c,t)[1][0];
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]];
const deg=(a,b)=>Math.abs(g.angle(a,b))*180/Math.PI;
// Rebuild reflections independently using polar angles; walk printed cap samples against receiver.
function mirror(p,s,axis){
  const [x,y]=sub(p,s),a=2*Math.atan2(axis[1]-s[1],axis[0]-s[0])-Math.atan2(y,x),radius=Math.hypot(x,y);
  return [s[0]+radius*Math.cos(a),s[1]+radius*Math.sin(a)];
}
function seamCheck(m){
  const r=g.solve(m),f=r.fold,S=r.tip, fixed=f.direction==='fixed';
  const C=f.crease,F=r.t,M=r.t2,close=g.angle(sub(M,S),sub(F,S));
  const [first,second]=fixed?[f.cap.slice(0,f.contact.length),f.cap.slice(f.contact.length)]:[
    f.cap.slice(f.contact.length).reverse().map(c=>c.slice().reverse()),f.cap.slice(0,f.contact.length).reverse().map(c=>c.slice().reverse())];
  const mate=second.reverse().map(c=>c.slice().reverse());
  let error=0;
  for(let i=0;i<f.contact.length;i++)for(let j=0;j<=64;j++){
    const t=j/64,expected=point(f.contact[i],t);
    const x=point(first[i],t),y=point(mate[i],t);
    const back=p=>fixed?mirror(p,S,F):g.rotate(mirror(p,S,M),S,close);
    error=Math.max(error,g.dist(expected,back(x)),g.dist(expected,back(mirror(y,S,C))));
  }
  assert.ok(error<minTol);
  assert.ok(g.dist(F,g.rotate(M,S,close))<minTol);
  assert.ok(Math.abs(g.dist(F,S)-g.dist(M,S))<minTol);
  // Read the actual OPEN output edges, rotate the moving neighbour around the sewn tip.
  const left=f.final[f.fixed.length-1],right=f.final[f.fixed.length+f.cap.length].map(p=>g.rotate(p,S,close));
  const kink=deg(sub(left.at(-1),left.at(-2)),sub(right[1],right[0]));
  assert.ok(kink<1e-8);
  return {edge:m.target.edge,fold:m.fold,backoff:m.backoff,leg_mm:f.legA,kink_before_deg:f.originalKink,kink_after_deg:kink,max_folded_error_mm:error};
}
const hand={format:'dart-apex/1',unit:'mm',name:'纸板手算',apex:[0,0],start:[-12,35],
 seams:[{name:'W1',points:[[-40,35]]},{name:'L',points:[[-40,-40]]},{name:'T',points:[[40,-40]]},{name:'R',points:[[40,35]]},{name:'W2',points:[[12,35]]}],target:{edge:3,t:40/75},backoff:0};
const analytical=g.solve({...hand,fold:'fixed'}).fold;
assert.ok(g.dist(analytical.crease,[40,40*12/35])<minTol);
assert.ok(g.dist(analytical.point,[40,-40*12/35])<minTol);
assert.equal(g.solve(hand).fold,undefined);
const cases=[];
for(const edge of [3,4,5])for(const backoff of [0,18,25])for(const fold of ['fixed','moving'])
  cases.push(seamCheck({...g.sample,target:{edge,t:.5},backoff,fold}));
assert.throws(()=>g.solve({...g.sample,fold:'fixed',target:{edge:3,t:.001}}),/交点/);
assert.throws(()=>g.solve({...g.sample,fold:'invalid'}),/折向/);
console.log(JSON.stringify({hand_unfolded_center_mm:analytical.crease,hand_folded_center_mm:analytical.point,expected_y_abs_mm:480/35,cases,legacy_preserved:true},null,2));
