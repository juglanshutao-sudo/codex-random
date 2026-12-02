const assert=require('node:assert/strict'), fs=require('node:fs');
const R=require('../engine.js'), fixture=require('../evidence/v0.json');
const empty=R.initial(), wrap={start:0,pitch:2,dir:-1}, sample=R.place(empty,wrap);
assert.throws(()=>R.place(sample,wrap));
for(const bad of [{start:.5,pitch:1,dir:1},{start:0,pitch:0,dir:1},{start:99,pitch:2,dir:1},null])
  assert.throws(()=>R.place(empty,bad));
for(const [kind,model] of Object.entries(fixture.cases)){
  const s=model.moves.reduce(R.place,empty);
  assert.equal(kind==='draw'?R.margin(s,0):R.reason(s), kind==='draw'?0:kind);
  assert.deepEqual(s.scores,model.scores);
  assert.equal(R.options(s).length,0);
  assert.throws(()=>R.place(s,wrap));
}
function independent(s) {
  const st=R.stages[s.stage], occupied=new Set(), scores=[0,0];
  s.moves.forEach((raw,i)=>{
    let j=raw.start, pts=st.values[j];
    for(let k=0;k<3;k++){
      assert.ok(!occupied.has(j));occupied.add(j);pts+=st.values[j];
      j=(j+st.values.length+raw.dir*raw.pitch)%st.values.length;
    }
    scores[(st.first+i)%2]+=pts;
  });
  return scores;
}
let inspected=0;
for(let k=0;k<3;k++){
  for(const m of R.options(R.initial(k))){
    let s=R.place(R.initial(k),m);
    assert.deepEqual(s.scores,independent(s));
    while(R.options(s).length){
      const moves=R.options(s);s=R.place(s,moves[(m.start+m.pitch)%moves.length]);
      assert.deepEqual(s.scores,independent(s));
    }
    inspected++;
  }
}
const tactical=fixture.tactical, fork=tactical.start.reduce(R.place,empty);
const best=R.computer(fork);
assert.equal(R.value(R.place(fork,best),fork.turn),20);
for(const bad of [
  {format:'old',mode:'duo',rounds:[[]]},
  {format:'rack-reckon/1',mode:'duo',rounds:[[wrap,wrap]]},
  {format:'rack-reckon/1',mode:'cpu',rounds:[[],[]]},
  {format:'rack-reckon/1',mode:'bot',rounds:[[]]},
  {format:'rack-reckon/1',mode:'duo',rounds:[Array(5).fill(wrap)]}
]) assert.throws(()=>R.unpack(bad));
const tournament=JSON.parse(fs.readFileSync(require.resolve('../evidence/campaign.json')));
assert.deepEqual(R.pack(R.unpack(tournament),tournament.mode),tournament);
for(const s of R.unpack(tournament)) {assert.ok(R.reason(s));assert.deepEqual(independent(s),s.scores);}
console.log(inspected+' opening continuations independently scored; draw, blocked, capped, collisions, minimax, replay corruption and full campaign verified');

// Enumerate triples from positions and repeated stepping. This cross-check uses
// no engine bitmasks or termination helpers to derive the response groups.
function freeTriples(stage,moves) {
  if(moves.length===4) return [];
  const board=R.stages[stage], occupied=new Set(), size=board.values.length;
  function positions(m) {
    const out=[m.start];
    for(let tooth=1;tooth<3;tooth++){
      let next=out.at(-1);
      for(let tick=0;tick<m.pitch;tick++) next=(size+next+m.dir)%size;
      out.push(next);
    }
    return out;
  }
  for(const move of moves) for(const cell of positions(move)) occupied.add(cell);
  const out=[];
  for(let start=0;start<size;start++) for(const pitch of board.pitches) for(const dir of [-1,1]){
    const move={start,pitch,dir};
    if(positions(move).every(cell=>!occupied.has(cell))) out.push(move);
  }
  return out;
}
function signatures(moves) {
  return moves.map(m=>[m.start,m.pitch,m.dir].join('/')).sort();
}
let evaluated=0;
for(const sEnd of R.unpack(tournament)){
  let s=R.initial(sEnd.stage);
  for(const played of sEnd.moves){
    const alternatives=freeTriples(s.stage,s.moves);
    const locks=s.moves.length===3?[]:alternatives.filter(m=>!freeTriples(s.stage,[...s.moves,m]).length);
    for(const m of alternatives){
      const analysis=R.analyze(s,m);
      assert.deepEqual(signatures(analysis.replies),signatures(freeTriples(s.stage,[...s.moves,m])));
      assert.deepEqual(signatures(analysis.locks),signatures(locks));
      evaluated++;
    }
    s=R.place(s,played);
  }
}
console.log(evaluated+' proposals checked against independent reply and immediate-block enumeration');
