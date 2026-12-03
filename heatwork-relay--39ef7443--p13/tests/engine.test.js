'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
require('../engine.js'); require('../levels.js');
const E=Heatwork, [intro, wings, slow, night]=HeatworkLevels;
const fixtures=JSON.parse(fs.readFileSync(path.join(__dirname,'../evidence/v0/probe.json')));
test('hand trace swaps first, doses simultaneously and includes the lower window boundary',()=>{
  const home=E.start(intro);
  assert.deepEqual(E.preview(intro,home,'L'),{beat:1,racks:[{id:'B',heat:3},{id:'A',heat:2},{id:'C',heat:1}],ready:['B','C'],burnt:[]});
  const after=E.step(intro,home,'LC');
  assert.deepEqual(after.ledger,[{id:'C',heat:1,beat:1,zone:2}]);
  assert.deepEqual(home,E.start(intro));
});
test('equality with upper limit, equality with deadline and zero-dose FIFO intake',()=>{
  const custom={id:'fixture',rules:[[1,3,9],[3,3,1],[1,6,9],[2,6,10]]};
  const after=E.step(custom,E.start(custom),'LB');
  assert.equal(after.status,'play');assert.deepEqual(after.racks[0],{id:'D',heat:0});
  assert.equal(after.ledger[0].heat,3);assert.equal(after.front,4);
  const late=E.step(custom,E.start(custom),'L-');
  assert.equal(late.status,'lost');assert.deepEqual(late.reason,{type:'late',ids:['B']});
});
test('an over-window ware ends the shift before any other dispatch',()=>{
  const custom={id:'fixture',rules:[[1,1,2],[1,8,8],[1,8,8]]};
  const s=E.start(custom);
  assert.deepEqual(E.preview(custom,s,'L').ready,[]);
  assert.throws(()=>E.step(custom,s,'LB'));
  const end=E.step(custom,s,'L-');
  assert.deepEqual(end.reason,{type:'over',ids:['A']});assert.deepEqual(end.ledger,[]);
  assert.throws(()=>E.step(custom,end,'L-'));
});
test('an immediately available sale spoils slow-release while deferral wins',()=>{
  const fork=E.replay(slow,['L-','LB']);
  assert.ok(E.preview(slow,fork,'R').ready.includes('D'));
  const rash=E.step(slow,fork,'RD'), quiet=E.step(slow,fork,'R-');
  assert.equal(rash.status,'play');assert.equal(E.solve(slow,rash).moves,null);
  assert.equal(E.solve(slow,quiet).moves.length,4);
});
test('independent Python graph witnesses agree on all minimal horizons and prizes',()=>{
  for(const [i,l] of HeatworkLevels.entries()){
    const fixture=fixtures[i], prefix=[];
    assert.deepEqual(l.rules,fixture.rules);
    for(const [k,n] of fixture.solution)prefix.push((k?'R':'L')+(n===null?'-':E.idFor(n)));
    assert.equal(E.replay(l,prefix).status,'won');
    const plan=E.solve(l,E.start(l)).moves, s=E.replay(l,plan);
    assert.equal(plan.length,prefix.length);assert.equal(s.status,'won');
    assert.equal(new Set(s.ledger.map(x=>x.id)).size,l.rules.length);
    assert.ok(s.racks.every(x=>x===null));assert.equal(s.front,l.rules.length);
    assert.deepEqual(E.decode(HeatworkLevels,E.encode(l,plan)).state,s);
    assert.ok(s.ledger.every(x=>{const r=E.ruleFor(l,x.id);return r[0]<=x.heat&&x.heat<=r[1]&&x.beat<=r[2];}));
  }
});
test('right opening cannot win chapter 2; left opening has a winning successor',()=>{
  const home=E.start(wings);
  for(const sale of ['-',...E.preview(wings,home,'R').ready])assert.equal(E.solve(wings,E.step(wings,home,'R'+sale)).moves,null);
  assert.ok(E.solve(wings,E.step(wings,home,'L-')).moves);
});
test('malformed, stale, terminal and oversized input rejects atomically',()=>{
  for(const s of [null,'','HR2/first-impression','HR1/missing','HR1/first-impression/RF','HR1/first-impression/LB/LC/LA/R-','x'.repeat(129)])assert.throws(()=>E.decode(HeatworkLevels,s));
  for(const r of [null,{id:'!',rules:[]},{id:'bad',rules:[[1,2,1],[3,2,4],[1,2,1]]}])assert.throws(()=>E.start(r));
  assert.throws(()=>E.replay(night,Array(22).fill('L-')));
  assert.throws(()=>E.preview(intro,E.start(intro),'N'));
});
test('forensics locate the earlier boundary even after multiple doomed turns and do not mutate history',()=>{
  const history=['L-','LB','RD','L-'];
  const s=E.replay(slow,history);
  assert.equal(s.status,'play');
  const result=E.diagnose(slow,history);
  assert.deepEqual(result.prefix,['L-','LB']);
  assert.equal(result.beat,3);assert.equal(result.actual,'RD');assert.equal(result.alternate,'R-');
  assert.equal(result.witness[result.beat-1],result.alternate);
  assert.equal(E.replay(slow,result.witness).status,'won');
  assert.equal(E.solve(slow,E.replay(slow,history.slice(0,3))).moves,null);
  assert.deepEqual(E.replay(slow,history),s);
  const alternate=E.replay(slow,result.witness.slice(0,3));
  assert.equal(alternate.front,4);assert.equal(s.front,5);
});
test('diagnosis finds a losing swap, a late sale, an overfire; viable or malformed records are handled',()=>{
  for(const [l,moves,beat] of [[wings,['R-'],1],[intro,['LB','L-','LA'],3],[intro,['L-','R-'],2]]){
    const d=E.diagnose(l,moves);
    assert.equal(d.beat,beat);
    assert.equal(d.actual,moves[beat-1]);
    assert.equal(E.replay(l,d.witness).status,'won');
    assert.deepEqual(d.prefix,moves.slice(0,beat-1));
    if(l===wings)assert.equal(d.alternate,'L-');
  }
  assert.equal(E.diagnose(intro,[]),null);
  assert.equal(E.diagnose(intro,['LB','LC','LA']),null);
  assert.throws(()=>E.diagnose(intro,['QQ']));
});
