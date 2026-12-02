const assert=require('node:assert/strict');
const E=require('../engine');
const test=require('node:test');

test('probe derives newly exposed evidence, does not charge duplicate windows',()=>{
  const s=E.create(), before=E.preview(s,'horizontal',8);
  assert.equal(before.unknown,6); assert.deepEqual(before.risk,[]);
  E.apply(s,'probe',15); const receipt=E.save(s);
  assert.match(E.apply(s,'probe',15),/fully mapped/); assert.equal(E.save(s),receipt);
  assert.deepEqual(E.preview(s,'horizontal',8).risk,['Trilobite','Ammonite']);
});
test('safe cut isolates specimen and remaining guide stops at the block edge',()=>{
  const s=E.create();E.apply(s,'horizontal',14);
  assert.deepEqual(s.status,['buried','buried','lifted']);
  assert.match(E.preview(s,'vertical',26).error,/lifted/);
  assert.equal(E.preview(s,'vertical',8).across.length,3);
  E.apply(s,'vertical',8);assert.equal(s.ending,'complete');assert.equal(s.budget,3);
  assert.match(E.apply(s,'probe',8),/closed/);
});
test('fracture branch collects surviving specimen; restored ending matches',()=>{
  const s=E.create(); E.apply(s,'horizontal',8);
  assert.deepEqual(s.status,['broken','broken','lifted']);assert.equal(s.ending,'closed');
  assert.deepEqual(E.restore(E.save(s)),s);
});
test('shifts can close survey without cutting a fossil',()=>{
  const s=E.create();
  for(let i=0;i<36 && !s.ending;i++) E.apply(s,'probe',i);
  assert.equal(s.budget,1);assert.equal(s.ending,'closed');
  assert.deepEqual(s.status,['buried','buried','buried']);
});
test('invalid coordinates, modes, boundary and malformed journals reject',()=>{
  const s=E.create(); const before=E.save(s);
  for(const action of [['probe',-1],['probe',36],['horizontal',35],['xx',7],['vertical',5]])
    assert.ok(E.apply(s,...action));
  assert.equal(E.save(s),before);
  for(const raw of ['null','{','{}','{"v":1,"seed":"a","moves":[null]}','{"v":1,"seed":"a","moves":[{"mode":"vertical","cell":5}]}'])
    assert.throws(()=>E.restore(raw));
  for(const code of ['','a'.repeat(25),'é','_']) assert.throws(()=>E.create(code));
});
test('1,024 deterministic, distinct, two-cut seeded layouts with connected footprints',()=>{
  const layouts=new Set();
  for(let k=0;k<1024;k++){
    const id='SAMPLER-'+k,s=E.create(id);
    assert.deepEqual(s.groups,E.create(id.toLowerCase()).groups);
    layouts.add(JSON.stringify(s.groups));
    assert.equal(new Set(s.groups.flat()).size,9);
    for(const g of s.groups) {
      const neighbors=(a,b)=>Math.abs(a%6-b%6)+Math.abs(Math.floor(a/6)-Math.floor(b/6))===1;
      assert.ok(g.some(i=>g.filter(j=>neighbors(i,j)).length===2));
    }
    let moves=E.solution(s.groups);assert.equal(moves.length,2);
    moves.forEach(m=>assert.equal(E.apply(s,m.mode,m.cell),null));
    assert.equal(s.ending,'complete');assert.equal(s.budget,3);
  }
  assert.ok(layouts.size>1000);console.log('distinct plates',layouts.size);
});
