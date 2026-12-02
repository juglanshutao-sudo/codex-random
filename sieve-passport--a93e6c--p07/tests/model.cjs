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
test('V2 accepts earlier oversized exports, normalizes digits and preserves foreign metadata',()=>{
  const source={...flat,pan_g:'0'.repeat(151000)+'20',lab_note:'N'.repeat(148900),
    sieves:flat.sieves.map((r,i)=>({...r,lab_row:i}))};
  const original=JSON.stringify(source);
  const out=S.serialize(S.readReport({format:'sieve-passport/1',input:source}));
  const opened=S.readReport(JSON.parse(out));
  assert.equal(JSON.stringify(source),original);
  assert.equal(opened.pan_g,20); assert.equal(opened.lab_note,source.lab_note);
  assert.equal(opened.sieves[2].lab_row,2);
  assert.equal(S.serialize(opened),out);
  const foreign={...flat,notes:{nested:['original']}};
  S.readReport({format:'sieve-passport/1',input:foreign}).notes.nested[0]='changed';
  assert.equal(foreign.notes.nested[0],'original');
  assert.ok(Buffer.byteLength(out)<150000+3000);
});
test('128 weighed sieves with near-budget UTF-8 extensions survive edits and a full round trip',()=>{
  const input={...flat,initial_g:128000,pan_g:0, name:'岩'.repeat(160), target_pct:33.333333,
    lab_note:'粒'.repeat(349500),
    sieves:Array.from({length:128},(_,i)=>({mm:1000000-i*0.000001,retained_g:1000,
        weighing:{tare_g:987654.123456,gross_g:988654.123456}}))};
  const out=S.serialize(input);
  assert.ok(Buffer.byteLength(out)<S.maxFileBytes);
  assert.equal(S.serialize(S.readReport(JSON.parse(out))),out);
  assert.throws(()=>S.readReport({format:'sieve-passport/1',input:{...input,lab_note:'粒'.repeat(360000)}}),/1 MiB/);
});
test('V3 exact tare arithmetic, rejection of negative or conflicting measurements',()=>{
  assert.equal(S.netWeighing({tare_g:'0.999999',gross_g:1}),0.000001);
  assert.equal(S.netWeighing({tare_g:10,gross_g:10}),0);
  assert.throws(()=>S.netWeighing({tare_g:20,gross_g:19}),/大于等于/);
  const a={...flat,pan_weighing:{tare_g:12.005,gross_g:32.005}};
  assert.deepEqual(S.readReport(JSON.parse(S.serialize(a))),a);
  assert.throws(()=>S.report({...a,pan_g:19}),/不一致/);
  assert.throws(()=>S.report({...a,sieves:[{mm:1,retained_g:80,weighing:{tare_g:10,gross_g:89}}]}),/不一致/);
});
test('V3.1 top-level metadata round trips independently of the regenerated report fields',()=>{
  const doc={...S.report(flat),lab_record_id:'LAB-712',attachments:{ids:['测-1']},result:{status:'stale'}};
  Object.defineProperty(doc,'__proto__',{value:{literal:'kept as data'},enumerable:true});
  doc.constructor={lot:'C9'};
  const edited=S.readReport(doc);
  edited.target_pct=35;
  doc.attachments.ids[0]='altered after import';
  const exported=S.report(edited);
  assert.equal(exported.lab_record_id,'LAB-712');
  assert.deepEqual(exported.attachments.ids,['测-1']);
  assert.equal(exported.result.status,'within_tolerance');
  assert.equal(exported.input.target_pct,35);
  assert.ok(exported.result.percentiles.some(q=>q.percent===35));
  assert.deepEqual(exported.__proto__,{literal:'kept as data'});
  assert.deepEqual(exported.constructor,{lot:'C9'});
  assert.equal(Object.getPrototypeOf(exported),Object.prototype);
  exported.attachments.ids[0]='mutated export';
  const again=JSON.parse(S.serialize(S.readReport(JSON.parse(S.serialize(edited)))));
  assert.deepEqual(again.attachments.ids,['测-1']);
  assert.equal(again.lab_record_id,'LAB-712');
  assert.equal(Object.hasOwn(S.report(flat),'lab_record_id'),false);
});
test('V3.1 report-level and input-level metadata share the 1 MiB cap',()=>{
  const doc={format:'sieve-passport/1',input:{...flat,note:'a'.repeat(540000)},extra:'粒'.repeat(180000)};
  assert.throws(()=>S.readReport(doc),/1 MiB/);
  const small=S.readReport({...doc,extra:'粒'.repeat(150000)});
  assert.equal(JSON.parse(S.serialize(small)).extra.length,150000);
});
test('V3.2 rejects lossy numeric metadata at every supported level, preserving quoted identifiers',()=>{
  const input={...flat,pan_weighing:{tare_g:50,gross_g:70}};
  const bad=JSON.parse('9223372036854775806');
  for(const value of [bad,-bad,Infinity,-Infinity,NaN]){
    const nested={at:[null,{values:[value]}]};
    const row={...input.sieves[0],weighing:{tare_g:1,gross_g:21,meta:nested}};
    for(const doc of [
      {input,trace:nested}, {input:{...input,trace:nested}},
      {input:{...input,sieves:[{...input.sieves[0],trace:nested},...input.sieves.slice(1)]}},
      {input:{...input,sieves:[row,...input.sieves.slice(1)]}},
      {input:{...input,pan_weighing:{...input.pan_weighing,trace:nested}}}
    ]) assert.throws(()=>S.readReport({format:'sieve-passport/1',...doc}),/长编号.*双引号/);
  }
  const trace=['9223372036854775806',Number.MAX_SAFE_INTEGER,Number.MIN_SAFE_INTEGER,2.125];
  const doc={format:'sieve-passport/1',input,trace};
  assert.deepEqual(JSON.parse(S.serialize(S.readReport(doc))).trace,trace);
});
