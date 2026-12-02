const test = require('node:test');
const assert = require('node:assert/strict');
const E = require('../exchange.js');
test('every chart has a paid, on-time, cash-positive winning itinerary', () => {
  const variants = new Set();
  for (let seed = 0; seed < 1024; seed++) {
    const w = E.chart(seed);
    const route = E.witness(w);
    const s = E.replay({format:'brine-1', seed, actions:route});
    assert.equal(s.result, 'won', 'seed ' + seed);
    assert.ok(s.cash >= w.goal && s.done.length >= 2);
    variants.add(JSON.stringify([w.ports,w.orders,w.goal]));
  }
  assert.equal(variants.size,1024);
});
test('an empty early settlement loses; illegal actions and fabricated cargo are rejected', () => {
  const w = E.chart(318), s = E.start(w);
  assert.equal(E.move(w,s,['close']).result,'lost');
  for(const a of [['buy',100],['buy',1.1],['sell',0,1],['sail',0],['deliver',0]]) {
    assert.throws(()=>E.move(w,s,a));
  }
  assert.equal(s.actions.length,0);
});
test('exported actions reconstruct the same state, and unknown actions or illegal seeds fail', () => {
  const w=E.chart(27);
  const s=E.witness(w).reduce((state,a)=>E.move(w,state,a),E.start(w));
  assert.deepEqual(E.replay(E.ticket(s)),s);
  assert.throws(()=>E.replay({...E.ticket(s),seed:-1}));
  assert.throws(()=>E.replay({...E.ticket(s),actions:[['mystery']]}));
});
