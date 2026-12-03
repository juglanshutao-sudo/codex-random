'use strict';
const fs=require('node:fs'),path=require('node:path'),A=require('node:assert/strict');
const P=require('../engine'),D=require('../drawing'),base=path.resolve(__dirname,'..');
const src=k=>fs.readFileSync(path.join(base,'examples',k+'.picot'),'utf8');
require('./core.cjs');
const embedded=require('node:vm').runInNewContext(fs.readFileSync(path.join(base,'samples.js'),'utf8')+';Samples');
for(const [k,v] of Object.entries(embedded)) A.equal(v,src(k));
const expect={tideflower:[6,6,156,30,6,11],reed:[5,4,92,15,4,8],clover:[3,0,48,7,2,0]};
for(const [name,wanted] of Object.entries(expect)){
  const data=src(name),m=P.compile(data),u=Array.from(m.units.values());
  const counts=[u.filter(s=>s.kind==='R').length,u.filter(s=>s.kind==='C').length,m.ds,m.defs.size,m.joins.length,m.steps.filter(s=>s.kind==='RW').length];
  A.deepEqual(counts,wanted,name);A.deepEqual(m.errors,[]);
  const svg=D.sheet(m);
  A.equal((svg.match(/data-join="/g)||[]).length,m.joins.length);
  for(const j of m.joins){A.ok(j.target.event<j.event);A.ok(svg.includes(P.witness(j)));}
  for(const s of m.steps) A.ok(svg.includes('#'+s.num+' '));
  A.ok(!/NaN|Infinity/.test(svg));
  console.log(name,counts.join(' / '));
}
const r=P.compile(src('reed'));
A.deepEqual(r.joins.map(j=>j.value),['r0.right','r1.right','r2.right','r3.right']);A.equal(r.units.get('r4').xy[0],252);
A.equal(P.compile(src('clover')).joins.at(-1).use,2);
const bad=['',src('reed').replace('end\n',''),src('reed').replace('4 -arch','0 -arch'),src('reed').replace('R r$i','R r0'),src('clover').replace('-outer','-tip'),src('clover').replace('-64','1e8'),src('reed').replace('repeat 4','repeat 999')];
for(const s of bad)A.throws(()=>P.compile(s));
A.throws(()=>P.compile('x'.repeat(80001)));
const a=P.compile('title <&>\nR constructor 0 0 0 -75 25 : 1 -p 1 +constructor.p 1');
A.equal(a.joins[0].status,'ok');A.ok(D.sheet(a).includes('&lt;&amp;&gt;'));
console.log('边界、重复段来源、全部印样接点及顺序核对通过。');
