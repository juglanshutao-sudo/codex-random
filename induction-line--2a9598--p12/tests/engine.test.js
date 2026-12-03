'use strict';
const test=require('node:test'), assert=require('node:assert/strict'), E=require('../game');
function diagnostic(g) {
  const pool=E.possible(g), a=E.last(g);
  const split=c=>{const n=pool.filter(r=>E.predicts(r,a,c)).length;return Math.max(n,pool.length-n);};
  return [...E.cards].sort((b,c)=>split(b)-split(c))[0];
}
test('Seeded play can prove each secret within the budget',()=>{
  const secrets=new Set();
  for(let seed=0;seed<500;seed++){
    const g=E.create(seed);
    assert.ok(E.possible(g).length>=3);
    secrets.add(g.secret);
    while(E.possible(g).length>1){
      const previous=E.possible(g).length; E.move(g,{kind:'test',value:diagnostic(g)});
      assert.ok(E.possible(g).length<previous);
    }
    E.move(g,{kind:'claim',value:E.possible(g)[0]});
    assert.equal(g.status,'won');assert.deepEqual(g,E.replay(seed,g.actions));assert.ok(g.trials>=0);
  }
  assert.equal(secrets.size,10);
});
test('Rejection leaves predecessor intact; same card can change verdict',()=>{
  const g=E.create(417); // rank moves backwards, 1 -> 3 -> 2
  const start=[...g.line], a=E.last(g);
  E.move(g,{kind:'test',value:1});assert.deepEqual(g.line,start);
  E.move(g,{kind:'test',value:2});assert.equal(E.last(g),2);
  E.move(g,{kind:'test',value:1});assert.equal(E.last(g),1);assert.notEqual(a,2);
});
test('Every wrong guess produces an actionable counterexample',()=>{
  for (let seed=0;seed<60;seed++) for(const guess of E.all){
    const g=E.create(seed);if(guess===g.secret)continue;
    const line=[...g.line];E.move(g,{kind:'claim',value:guess});const e=g.evidence.at(-1);
    assert.equal(e.a,E.last(g));assert.ok(E.agrees(g.secret,e));assert.ok(!E.agrees(guess,e));
    assert.deepEqual(g.line,line);
    E.move(g,{kind:'test',value:e.b});assert.equal(g.evidence.at(-1).yes,e.yes);
  }
});
test('Finite failures, exhausted tests, terminal replay and invalid actions',()=>{
  const g=E.create(417);
  for(let i=0;i<6;i++)E.move(g,{kind:'test',value:1});
  assert.throws(()=>E.move(g,{kind:'test',value:1}));assert.equal(g.status,'open');
  E.move(g,{kind:'claim',value:4});E.move(g,{kind:'claim',value:5});assert.equal(g.status,'lost');
  assert.deepEqual(E.replay(417,g.actions),g);assert.throws(()=>E.move(g,{kind:'claim',value:g.secret}));
  for(const x of [-1,Infinity,1000000,1.2,'12'])assert.throws(()=>E.create(x));
  assert.throws(()=>E.replay(417,[{kind:'test',value:9}]));
});
module.exports={diagnostic};
