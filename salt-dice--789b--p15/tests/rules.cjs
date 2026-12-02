'use strict';
const assert=require('node:assert/strict');
const S=require('../game.js');
const state=S.initial('BRINE-17');
const act=a=>S.step(state,a);
const fail=a=>{const snapshot=JSON.stringify(state);assert.throws(()=>act(a));assert.equal(JSON.stringify(state),snapshot);};
fail('bank');fail('z0');fail('unknown');
for(let i=0;i<600;i++){act('z1');act('z0');}
assert.equal(state.actions.length,0);
act('z1');act('draw');act('draw');
assert.equal(state.load,12);
assert.deepEqual(S.census(state),[3,4,0,3]);
assert.deepEqual(S.outlook(state),{n:10,fault:3,draw:99,sieve:135,bank:120});
fail('z2');act('bank');act('z2');act('sieve');
assert.equal(state.sieves,1);assert.equal(state.shift,2);assert.equal(state.load,0);
assert.equal(state.bags[2].length,11);
act('draw');act('draw');act('bank');act('draw');act('z0');act('draw');act('bank');
assert.equal(state.done,true);assert.equal(state.bank,25);fail('draw');
assert.deepEqual(S.restore(S.pack(state)),state);
for(const bad of [{},null,{...S.pack(state),actions:[...state.actions,'draw']},{...S.pack(state),actions:['draw','z1']},{...S.pack(state),seed:'不合规则'},{...S.pack(state),mode:['gale']},{...S.pack(state),mode:undefined}])
  assert.throws(()=>S.restore(bad));
const empty=S.initial('TINY');empty.bags=[[2],[],[]];S.step(empty,'draw');
assert.deepEqual([empty.done,empty.bank,empty.ledger.at(-1).reason],[true,6,'empty']);
const noFilter=S.initial('TINY');noFilter.sieves=0;
assert.throws(()=>S.step(noFilter,'sieve'));
const bust=S.initial('TINY');bust.bags[0]=[3,2];
S.step(bust,'draw');S.step(bust,'draw');assert.deepEqual([bust.load,bust.bank,bust.ledger[0].lost],[0,0,6]);
console.log('Known voyage, 1,200 route previews, illegal moves, protected fault, ordinary fault, depletion, final score and replay passed.');

const policies={
  first:{threshold:1,protect:Infinity}, steady:{threshold:6,protect:4}, deep:{threshold:12,protect:6}
};
const samples=512;
const results=[];
for(const [mode,m] of Object.entries(S.modes)) for(const [policy,v] of Object.entries(policies)) {
  let total=0,wins=0,filters=0,faults=0;
  const scores=[];
  for(let seed=0;seed<samples;seed++){
    const s=S.initial('TIDE-'+seed,mode);
    while(!s.done) {
      if(!s.locked){
        // Each heuristic sees only the public count ledger; no access to draw order.
        const ratings=S.regions.map((_,i)=>{
          const b=S.census(s,i),n=b.reduce((a,t)=>a+t);
          return n?(b[0]+3*b[1]+6*b[2]-Math.min(v.threshold,8)*b[3])/n:-Infinity;
        });
        const dest=ratings.indexOf(Math.max(...ratings));
        if(dest!==s.zone) S.step(s,'z'+dest);
      }
      const o=S.outlook(s);
      const bag=s.bags[s.zone];
      assert.equal(o.draw,bag.reduce((sum,t)=>sum+(t===3?0:s.load+S.gains[t]),0));
      assert.equal(o.sieve,bag.reduce((sum,t)=>sum+s.load+S.gains[t],0));
      const act=s.load>=v.threshold || (s.load>0 && s.bank+s.load>=m.quota)?'bank':
        (s.load>=v.protect && s.sieves>0?'sieve':'draw');
      S.step(s,act);
      const drawn=s.events.filter(e=>e.action!=='bank').length;
      assert.equal(s.bags.flat().length+drawn,36+3*m.extra);
      assert.equal(s.bank,s.ledger.reduce((a,l)=>a+l.kept,0));
      assert.equal(s.sieves,m.sieves-s.events.filter(e=>e.action==='sieve').length);
      assert.ok(s.actions.length<90);
    }
    assert.deepEqual(S.restore(S.pack(s)),s);
    total+=s.bank;wins+=Number(s.bank>=m.quota);scores.push(s.bank);filters+=m.sieves-s.sieves;faults+=s.ledger.filter(e=>e.reason==='fault').length;
  }
  scores.sort((a,b)=>a-b);
  results.push({mode,policy,samples,wins,meanBank:+(total/samples).toFixed(3),medianBank:scores[samples>>1],min:scores[0],max:scores.at(-1),filters,faults});
}
console.log(JSON.stringify({seeds:'TIDE-0 … TIDE-511',policies:{first:'bank at 1',steady:'bank at 6; protect at 4',deep:'bank at 12; protect at 6'},results},null,2));
