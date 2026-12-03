const test = require('node:test');
const assert = require('node:assert/strict');
const L = require('../engine');
const [key, shuttle, weight] = L.cases;

test('24 distinct original calibration labels exclude each sealed root in its own file', () => {
  assert.equal(new Set(L.cases.flatMap(c => c.rows.map(([name]) => name))).size,24);
  for (const f of L.cases) {
    assert.equal(new Set(f.rows.map(r => r[1])).size,8);
    assert.ok(f.rows.every(([,root]) => !L.allRoots(f).includes(root)));
  }
});
test('public condition menu admits one condition per ledger, each error has a concrete row', () => {
  for (const f of L.cases) {
    for (const choice of ['*','a','i','u','iu']) {
      const err=L.counterexample(f,choice);
      assert.equal(Boolean(err),choice !== f.rules[1][2]);
      if (err) {
        assert.notEqual(err.actual,err.predicted);
        assert.ok(f.rows.some(([name,root]) => root === err.root && name === err.name));
      }
    }
  }
});
test('all 72 manually transcribed observations agree with forward derivation',() => {
  for (const f of L.cases) for (const [,root,observed] of f.rows) assert.deepEqual(L.rowForms(f,root),observed);
  const altered=structuredClone(key);
  altered.rows[0][2][1]='can';
  assert.equal(L.counterexample(altered,'i').actual,'can');
});
test('northern merger and reed contrast uniquely recover key',() => {
  assert.deepEqual(L.rowForms(key,'pum'),['tum','pum','pum']);
  assert.deepEqual(L.candidates(key),['pum']);
  assert.deepEqual(L.conflict(key,'tum'),{where:'芦汊',predicted:'tum',observed:'pum'});
});
test('shuttle allows two roots with different withheld predictions', () => {
  assert.deepEqual(L.candidates(shuttle),['kim','gim']);
  assert.deepEqual(L.guesses(shuttle),['him','gim']);
});
test('only reed accessory changes feasible roots; probe order and repetitions preserve evidence',() => {
  for (const [subset,expected] of [[[],2],[[0],2],[[2],2],[[0,2],2],[[1],1],[[2,1,0,1],1]]) {
    assert.equal(L.candidates(shuttle,subset).length,expected);
  }
  assert.deepEqual(L.guesses(shuttle,[1]),['gim']);
  assert.equal(L.fromWitness(shuttle,'gim',shuttle.witnesses[1]),'gan');
  assert.equal(L.derive('gim',shuttle.rules[1])[0]+'an','kan');
});
test('irreducibly equivalent old forms give a common prediction',() => {
  assert.deepEqual(L.candidates(weight),['sun','zun']);
  assert.deepEqual(L.guesses(weight),['sun']);
  assert.deepEqual(L.rowForms(weight,'zun'),['sun','sun','sun']);
});
test('seals are separate literals and match every final candidate',() => {
  for (const f of L.cases) assert.deepEqual(L.guesses(f,f.witnesses?[1]:[]),[f.seal]);
});
