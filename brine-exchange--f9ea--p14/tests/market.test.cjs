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
test('replay action verbs are scalar strings, rejecting array masquerades', () => {
  for (const op of ['wait','close']) assert.throws(()=>E.replay({format:'brine-1',seed:1847,actions:[[[op]]]}));
  for (const a of [['sail','1'],['sell',[0],1],['buy',true],['deliver',null]]) {
    assert.throws(()=>E.replay({format:'brine-1',seed:1847,actions:[a]}));
  }
});
test('voyage estimates quote the exact destination-day sales, contract cash and cargo without spending',()=>{
  const w=E.chart(1847), s=E.start(w);
  const options=E.manifests(w,s,1);
  assert.equal(options.length,5);
  const charter=options.find(x=>x.units===3), spare=options.find(x=>x.units===4);
  assert.deepEqual(charter.orders,[0]); assert.ok(spare.finalCash>charter.finalCash);
  const actual=spare.actions.reduce((state,a)=>E.move(w,state,a),s);
  assert.equal(actual.day,spare.arrival);assert.equal(actual.cash,spare.finalCash);
  assert.deepEqual(actual.hold,[0,0,0,0]);assert.deepEqual(s,E.start(w));
  assert.deepEqual(E.manifests(w,{...s,cash:0},1),[]);
});
