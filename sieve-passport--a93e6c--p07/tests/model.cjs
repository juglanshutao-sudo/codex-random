const assert = require('node:assert/strict');
const { test } = require('node:test');
const S = require('../model.js');
const [demo, fines, flat] = require('../examples.js');
const result = S.analyze(demo);
const q = (s,p) => S.analyze({...s,target_pct:p}).percentiles.find(v=>v.percent===p);
test('Memphis §2.8 seven printed values and three independently read diameters', () => {
  const expected=[95.46,88.65,80.87,60.12,24.30,10.37,3.89];
  assert.equal(result.recovered_g,617);
  result.rows.forEach((r,i)=>assert.ok(Math.abs(r.passing_pct-expected[i])<0.015));
  for (const [p,size] of [[10,0.14],[30,0.27],[60,0.42]]) assert.ok(Math.abs(q(demo,p).mm-size)<0.01);
});
test('Memphis Table 2 bottom fraction and independently reported passing',()=>{
  const r=S.analyze(fines);
  [100,97.8,92.32,88.41,83.10,75.30,62].forEach((v,i)=>assert.ok(Math.abs(r.rows[i].passing_pct-v)<0.01));
  assert.equal(q(fines,50).kind,'below'); assert.equal(q(fines,50).upper_mm,0.075);
});
test('exact thresholds, both censored tails and nonunique inverse',()=>{
  assert.equal(q(flat,10).kind,'below'); assert.equal(q(flat,90).kind,'above');
  assert.deepEqual([q(flat,50).lower_mm,q(flat,50).upper_mm],[1,2]);
  assert.equal(q(flat,20).kind,'measured'); assert.equal(q(flat,80).mm,4);
  assert.ok(Math.abs(q(flat,35).mm-Math.sqrt(0.5))<1e-10);
  assert.equal(q(flat,50.000001).kind,'interpolated');
});
test('mass gain and loss on inclusive checkbox boundary, no normalization of QA',()=>{
  for(const sign of [-1,1]){
    const b={...flat,pan_g:20+sign*0.5};
    assert.equal(S.analyze(b).status,'within_tolerance');
    const outside=S.analyze({...b,pan_g:20+sign*0.500001});
    assert.equal(outside.status,'review_required');assert.ok(outside.percentiles.every(p=>p.kind==='withheld'));
    assert.equal(Math.sign(outside.delta_g),sign);
  }
});
test('invalid inputs never generate a report; single sieve supported',()=>{
  for(const bad of [{pan_g:""},{pan_g:-1},{initial_g:0},{target_pct:100},{sieves:[]},{pan_g:Infinity},
    {sieves:[{mm:2,retained_g:0},{mm:2,retained_g:1}]},{sieves:[{mm:1,retained_g:0}],pan_g:0}])
    assert.throws(()=>S.report({...flat,...bad}));
  const s={...flat,sieves:[{mm:1,retained_g:80}]};
  assert.equal(q(s,20).kind,'measured'); assert.equal(q(s,30).kind,'above');
});
test('file round trip reanalyses input, ignores stale conclusions',()=>{
  const file=JSON.parse(JSON.stringify(S.report(flat))); file.result.status='invented';
  assert.deepEqual(S.report(S.readReport(file)),S.report(flat));
  assert.throws(()=>S.readReport({format:'other',input:flat}));
});
test('all committed reports reproduce directly from current implementation',()=>{
  for(const [i,name] of ['memphis-617','memphis-450','plateau'].entries()){
    assert.deepEqual(require('../examples/'+name+'.sieve.json'),S.report([demo,fines,flat][i]));
  }
});
