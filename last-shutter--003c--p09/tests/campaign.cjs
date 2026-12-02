const assert = require('node:assert/strict');
const E = require('../engine.js');
function campaign(seed) {
  const record = E.start(seed);
  let state;
  while (true) {
    state = E.replay(record);
    if(state.phase === 'ended' && state.round === E.ROUNDS) break;
    record.actions.push(state.phase==='choose' ? E.choices[state.mask][state.target][0] : state.phase==='ready'?'roll':'next');
  }
  return {record,state};
}
let shuts=0,blocked=0,oneDie=0;
for(let i=0;i<128;i++) {
  const run=campaign('table-'+i);
  const {state}=run;
  assert.deepEqual(campaign('table-'+i),run);
  assert.equal(state.scores.length,3);
  for(const round of state.rounds){
    const end=round.at(-1);
    if(end.move===null) blocked++;else{assert.equal(end.before,end.move);shuts++;}
    oneDie+=round.filter(t=>t.faces.length===1).length;
  }
}
assert.ok(shuts && blocked && oneDie);
const example=campaign('HARBOR-09');
const s=E.replay(E.start('HARBOR-09'));
for(const actions of [[],['next'],['roll','roll'],['roll',0],['roll',511],['roll','next']]) {
  assert.throws(()=>E.replay({version:1,seed:'HARBOR-09',actions}));
}
assert.throws(()=>E.start(' '));
assert.throws(()=>E.replay({...example.record,actions:[...example.record.actions,'next']}));
console.log('128 repeated three-round campaigns:',shuts,'shut rounds,',blocked,'blocked rounds,',oneDie,'one-die throws.');
console.log('Invalid actions, unsupported terminal transitions and empty seed rejected.');
console.log('Worked campaign HARBOR-09 banked:',example.state.scores.join(' + '),'=',example.state.scores.reduce((a,b)=>a+b));
if(process.argv.includes('--example')) {
  for(const [i,round] of example.state.rounds.entries()) {
    console.log('Round',i+1);
    for(const t of round) console.log('  Roll',t.faces.join('+'),'=',t.target,'·',t.move===null?'blocked':'close '+E.tiles(t.move).join('+'),'·',E.sum[t.move===null?t.before:t.before ^ t.move],'open points');
  }
}
