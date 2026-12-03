const assert=require('node:assert/strict');
const S=require('../geometry.js');
const sight=(lat,lon,h)=>({lat,lon,h});
const a=sight(0,0,30),b=sight(0,90,30);
const close=(x,y,lim=1e-9)=>assert.ok(Math.abs(x-y)<=lim,x+' versus '+y);
const records=[];
function check(name,sa,sb,kind) {
 const r=S.solve(sa,sb); assert.equal(r.kind,kind,name);
 for(const p of r.points) {
   close(S.norm(p),1); close(S.height(p,S.vector(sa.lat,sa.lon)),sa.h); close(S.height(p,S.vector(sb.lat,sb.lon)),sb.h);
 }
 records.push({name,kind:r.kind,margin:r.margin,sep:r.sep,points:r.points.map(S.coord)});
 return r;
}
const basic=check('symmetric',a,b,'two');
const predicted=basic.points.map(p=>S.height(p,S.vector(30,45)));
[75,15].forEach((v,i)=>close(predicted[i],v));
[45,-45].forEach((v,i)=>{close(S.coord(basic.points[i]).lat,v);close(S.coord(basic.points[i]).lon,45);});
assert.deepEqual(predicted.map(v=>S.keep(v-75,1)),[true,false]);
for (const p of basic.points) close(S.height(p,S.vector(0,45)),45);
check('tangent',{...a,h:45},{...b,h:45},'one');
check('impossible',{...a,h:60},{...b,h:60},'none');
check('same',a,a,'coincident');
check('parallel distinct',a,{...a,h:31},'parallel');
check('antipodal',a,sight(0,-180,-30),'coincident');
check('antipodal mismatch',a,sight(0,180,30),'parallel');
check('both at zenith',sight(14,20,90),sight(14,20,90),'one');
check('zenith foot',sight(0,0,90),sight(0,90,0),'one');
check('poles longitude irrelevant',sight(90,15,10),sight(90,-133,10),'coincident');
check('near same',a,sight(0,.000001,30),'uncertain');
check('near opposite',a,sight(0,179.999999,-30),'uncertain');
check('near same impossible',a,sight(0,.000001,31),'none');
check('tiny contradiction',{...a,h:45.00000000000001},{...b,h:45},'none');
check('generic near tangency',sight(30,0,45),sight(0,90,45),'uncertain');
const date=check('across dateline',sight(0,135,30),sight(0,-135,30),'two');
date.points.forEach(p=>close(Math.abs(S.coord(p).lon),180));
const map=S.projection(0,180);
const w=map(S.vector(20,179.99)),e=map(S.vector(20,-179.99));
assert.ok(w[2]>0 && e[2]>0 && Math.abs(w[0]-e[0])<.001);
assert.throws(()=>S.solve({...a,h:91},b));
let seed=289, maxErr=0;
function sample() {seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}
for(let i=0;i<1000;i++){
 const observer=S.vector(sample()*160-80,sample()*360-180);
 const sights=[0,1].map(()=>{const lat=sample()*160-80,lon=sample()*360-180;return sight(lat,lon,S.height(observer,S.vector(lat,lon)));});
 const r=S.solve(...sights); assert.equal(r.kind,'two','seed case '+i);
 const err=Math.min(...r.points.map(pt=>S.norm(pt.map((v,k)=>v-observer[k]))));
 assert.ok(err<1e-8); maxErr=Math.max(err,maxErr);
}
console.log(JSON.stringify({cases:records,symmetricThirdPredictions:predicted,generated:{seed:289,cases:1000,maxUnitChordError:maxErr}},null,2));
