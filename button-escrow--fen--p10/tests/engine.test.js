'use strict';
const test=require('node:test'), assert=require('node:assert/strict'), G=require('../engine.js');
test('opening payout, settlement, finite reserve and correct next player',()=>{
  const d=G.makeDeal(G.firstDeal), s=G.start();
  assert.deepEqual(G.pot(d,s),[1,1,1,0]); assert.equal(G.claim(d,s,0),-1);
  const p=G.apply(d,s,'pass');
  assert.deepEqual(G.pot(d,p),[1,1,2,1]); assert.deepEqual(p.stock,[2,3]);
  assert.deepEqual(G.apply(d,p,'take'),{lot:1,turn:0,passed:0,stock:[2,3],scores:[0,1]});
  assert.deepEqual(s,G.start());
  let q=s;for(let i=0;i<6;i++) q=G.apply(d,q,'pass');
  assert.throws(()=>G.apply(d,q,'pass')); assert.equal(q.passed,6);
});
test('deterministic legal records restore every score; corrupt and post-end moves reject',()=>{
  const seed=81,d=G.makeDeal(seed), moves=['pass','take','take','pass'];
  const r=G.replay(seed,moves);
  assert.deepEqual(r.deal,d);assert.deepEqual(r.states.at(-1),moves.reduce((s,m)=>G.apply(d,s,m),G.start()));
  for(const bad of [[],[-1,[]],[1,null],[2,['x']],[1,Array(8).fill('take')],[1,Array(7).fill('pass')],[1,Array(14).fill('take')]]) assert.throws(()=>G.replay(...bad));
});
test('solver agrees with independent exhaustive absolute terminal score including ties',()=>{
  function brute(d,s){
    if(s.lot===7) return s.scores[0]-s.scores[1];
    const candidates=[brute(d,G.apply(d,s,'take'))];
    if(s.stock[s.turn]) candidates.push(brute(d,G.apply(d,s,'pass')));
    return (s.turn?Math.min:Math.max)(...candidates);
  }
  const winners=new Set();
  for(let id=1;id<=90;id++) {
    const d=G.makeDeal(id),a=G.analyst(d);let s=G.start();
    const initial=a.forecast(s);
    let k=0;
    while(s.lot<7) {
      if (s.lot>=5) assert.equal(a.forecast(s)+s.scores[0]-s.scores[1],brute(d,s));
      s=G.apply(d,s,a.pick(s)); k++;
    }
    assert(k>=7&&k<=13); assert.equal(s.scores[0]-s.scores[1],initial); winners.add(Math.sign(initial));
  }
  assert.equal(winners.size,3);
});
