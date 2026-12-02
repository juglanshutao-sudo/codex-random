const assert = require('node:assert/strict');
const E = require('../engine.js');
const campaign = require('../campaign.js');
const dawn=campaign[0];
assert.match(E.validEntry(dawn,{},'B',0),/zero/);
assert.match(E.validEntry(dawn,{Y:0},'A',0),/already/);
assert.match(E.validEntry(dawn,{},'B',4),/base/);
assert.equal(E.validEntry(dawn,{B:3},'B',3),'');
assert.deepEqual(E.audit(dawn,{}).map(c=>c.incoming),[0,null,null]);
assert.deepEqual(E.audit(dawn,{Y:0}).map(c=>c.incoming),[0,0,null]);
assert.deepEqual(E.audit(dawn,{Y:2}).map(c=>c.status),['conflict','open','open']);
for(const p of campaign){
  const [map]=E.solve(p);
  assert.ok(E.isSolved(p,map));
  assert.deepEqual(E.solve(p,{...map}),[map]);
  for (const k of E.letters(p)) {
    const partial={...map};delete partial[k];assert.equal(E.isSolved(p,partial),false);
    assert.equal(E.solve(p,partial).length,1);
  }
}
assert.equal(E.solve({a:'CP',b:'IS',sum:'FUN',base:1}).length,0);
assert.equal(E.solve(dawn,{B:1,Y:1}).length,0);
assert.equal(E.solve(dawn,{A:4}).length,0);
assert.equal(E.solve(dawn,{X:1}).length,0);
assert.equal(E.solve({a:'A',b:'B',sum:'C',base:5},{},2).length,2);
assert.equal(E.isSolved({a:'A',b:'A',sum:'B',base:3},{A:2,B:1}),false);
console.log('PASS leading zero, duplicate digit, range, same digit, partial carries, conflicts, all seven complete and partial maps, invalid fixed symbols, solution limit, final overflow');
