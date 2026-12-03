'use strict';
const test=require('node:test'), assert=require('node:assert/strict'), E=require('../game');
test('Partitions cover exactly the visible candidates without mutating the hand or reading a hidden answer',()=>{
  for(const a of E.cards) for(const b of E.cards) {
    const p=E.partition(E.all,a,b);
    assert.deepEqual([...p.pass,...p.reject].sort((x,y)=>x-y),E.all);
    for(const r of p.pass) assert.ok(E.predicts(r,a,b));
    for(const r of p.reject) assert.ok(!E.predicts(r,a,b));
  }
});
test('Fresh seeded planner can solve via visible groups, with re-playable chosen pairs',()=>{
  let max=0;
  for(let i=0;i<256;i++){
    const seed=620000+i*127, g=E.create(seed);
    while(E.possible(g).length>1){
      const candidates=E.possible(g);
      const partitions=E.cards.map(card=>E.partition(candidates,E.last(g),card));
      const gain=partitions.map(p=>Math.min(p.pass.length,p.reject.length));
      const card=gain.indexOf(Math.max(...gain)), split=partitions[card];
      assert.ok(gain[card]>0);
      const compare=[split.pass[0],split.reject[0]];
      E.move(g,{kind:'test',value:card,compare});
      assert.deepEqual(g.actions.at(-1).compare,compare);
      assert.deepEqual(E.possible(g),g.evidence.at(-1).yes?split.pass:split.reject);
    }
    max=Math.max(max,6-g.trials);
    E.move(g,{kind:'claim',value:E.possible(g)[0]});
    assert.equal(g.status,'won');assert.deepEqual(E.replay(seed,g.actions),g);
  }
  console.log('256 held-out seeds, maximum trials before evidence isolates the rule:',max);
});
test('Invalid pair does not spend a trial; V1 saved actions replay unchanged',()=>{
  const g=E.create(417), original=structuredClone(g);
  for(const compare of [[1,1],[],[1,33],'bad']) {
    assert.throws(()=>E.move(g,{kind:'test',value:0,compare}));
    assert.deepEqual(g,original);
  }
  const tape=require('../evidence/win.json');
  assert.deepEqual(E.replay(tape.seed,tape.actions).actions,tape.actions);
});
