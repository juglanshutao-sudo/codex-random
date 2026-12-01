'use strict';
const assert=require('node:assert/strict');
const E=require('../rules.js');
let s=E.move(E.start(2),6,0);
const deck=s.deck.slice();
[deck[s.cursor],deck[s.cursor+1]]=[deck[s.cursor+1],deck[s.cursor]];
const actual=E.bot(s),swapped=E.bot({...s,deck});
assert.deepEqual(actual,swapped,'hidden replacement changed the chosen action');
const threat=E.study(E.start(),5);
assert.deepEqual(threat.map(r=>[r.afterScore,r.response.order]),[[3,0],[4,null]]);
const noPrivate=E.study(s,actual.pit);
assert.deepEqual(noPrivate,E.study({...s,deck},actual.pit));
let probes=0;
for(let seed=1;seed<=12;seed++){
  s=E.start(seed);
  while(s.turn<16){
    const copy={...s};
    for(const k of ['seed','deck','cursor','log'])Object.defineProperty(copy,k,{get(){throw Error('private input '+k);}});
    const chosen=E.bot(copy);
    assert.deepEqual(E.bot(s),chosen);
    const rows=E.study(copy,chosen.pit);
    for(const r of rows){
      assert.equal(r.afterScore,E.score(s,s.turn%2)+r.harvest+r.net);
      assert.equal(r.afterScore,r.vp+r.stock.reduce((a,b)=>a+b));
      assert.ok(r.response===null||r.response.pit>=0);
    }
    probes++;
    s=E.move(s,chosen.pit,chosen.slot);
  }
}
console.log(JSON.stringify({case:'LOT 002 / G / first contract',actual,swapped,privateGetterProbes:probes},null,2));
