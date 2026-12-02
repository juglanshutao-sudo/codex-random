const test=require('node:test'), assert=require('node:assert/strict');
const E=require('../engine');
const start={grain:5,coin:4,soil:3,levee:4,pending:0,seals:0};
test('seed and record validate schema and orders',()=>{
  assert.deepEqual(E.forecasts('kestrel'),['heat','heat','surge','surge','breeze','rain']);
  for(const seed of ['','<>','é','A'.repeat(25)])assert.throws(()=>E.replay(seed));
  for(const input of [null,{}, {format:'salt-council/1',seed:'A',actions:['toString']},{format:'salt-council/1',seed:'A',actions:Array(7).fill('draw')}])assert.throws(()=>E.readRecord(input));
});
test('pending salt affects the next harvest',()=>{
  const extracted=E.resolve(start,'draw','breeze',1);
  assert.equal(extracted.after.pending,3);assert.equal(extracted.after.soil,3);assert.equal(extracted.harvest,3);
  const next=E.resolve(extracted.after,'flush','breeze',2);
  assert.equal(next.after.soil,6);assert.equal(next.harvest,2);assert.equal(next.after.pending,-3);
  assert.deepEqual(start,{grain:5,coin:4,soil:3,levee:4,pending:0,seals:0});
});
test('levee repair averts same-week breach',()=>{
  const shore={...start,levee:1};
  assert.equal(E.resolve(shore,'mend','surge',1).breach,false);
  const spill=E.resolve(shore,'draw','surge',1);
  assert.equal(spill.breach,true);assert.equal(spill.after.levee,0);assert.equal(spill.after.soil,5);
});
test('dues precede the vote; an exact majority earns a seal',()=>{
  let s={...start,coin:5,levee:1};
  const turn=E.resolve(s,'mend','breeze',2);
  assert.equal(turn.after.coin,3);assert.equal(turn.ballot,2);assert.equal(turn.after.seals,1);
  assert.deepEqual(turn.votes.map(v=>v.yes),[true,false,true]);
});
test('zero treasury, resource floors and ceilings',()=>{
  assert.throws(()=>E.resolve({...start,coin:0},'mend','breeze',1));
  const r=E.resolve({...start,grain:0,coin:12,pending:3,soil:12,levee:0},'draw','surge',1);
  assert.equal(r.after.coin,12);assert.equal(r.after.grain,0);assert.equal(r.after.soil,12);
});
test('distinct ending plus export roundtrip',()=>{
  const fail=E.replay('KESTREL',Array(6).fill('draw')),win=E.replay('KESTREL',['draw','draw','draw','flush','flush','flush']);
  assert.equal(fail.ending.title,'The empty granary');assert.equal(win.ending.title,'A green inheritance');
  assert.deepEqual(E.readRecord(JSON.parse(JSON.stringify(E.record(win)))),win);
});
test('changing extraction to irrigation trades coin for next harvest and reverses the charter',()=>{
  const original=E.replay('KESTREL',['draw','draw','draw','flush','flush','flush']);
  const saved=JSON.stringify(original);
  const fork=E.compareOrder(original,1,'flush');
  assert.equal(fork.blocked,null);
  assert.deepEqual(fork.alternate.skies,original.skies);
  assert.deepEqual(fork.alternate.actions,['flush','draw','draw','flush','flush','flush']);
  assert.equal(fork.alternate.log[1].after.soil,0);
  assert.equal(fork.alternate.log[1].harvest,2);
  assert.equal(fork.alternate.ending.title,'A broken charter');
  assert.equal(fork.alternate.state.seals,1);
  assert.equal(JSON.stringify(original),saved);
});
test('a fork stops at the first order its treasury cannot afford',()=>{
  const original=E.replay('KESTREL',['draw','mend','mend','mend','mend']);
  const fork=E.compareOrder(original,1,'flush');
  assert.deepEqual(fork.blocked,{week:4,action:'mend'});
  assert.deepEqual(fork.alternate.actions,['flush','mend','mend']);
  assert.equal(fork.alternate.state.coin,0);
  assert.equal(fork.alternate.ending,null);
  assert.doesNotThrow(()=>E.replay('KESTREL',[...fork.alternate.actions,'draw']));
});
test('comparison accepts only an alternate work within issued weeks and keeps the preceding history',()=>{
  const game=E.replay('BRINE',['draw','mend','flush']);
  for(const [week,action] of [[0,'mend'],[4,'flush'],[1,'draw'],[1,'toString'],[1.5,'draw']])assert.throws(()=>E.compareOrder(game,week,action));
  const fork=E.compareOrder(game,3,'mend');
  assert.deepEqual(fork.alternate.log.slice(0,2),game.log.slice(0,2));
});

test('import and ledger forks require scalar action identifiers',()=> {
  const malformed={format:'salt-council/1',seed:'KESTREL',actions:[['draw']]};
  assert.throws(()=>E.readRecord(malformed), /Unknown public work/);
  assert.throws(()=>E.compareOrder(E.replay('KESTREL',['flush']),1,['draw']), /Unknown public work/);
});
