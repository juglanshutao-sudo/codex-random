const assert = require('node:assert/strict');
const {test} = require('node:test');
const e = require('../engine');
test('25 intersections, 56 undirected edges, reciprocal straight jumps only', () => {
  assert.equal(e.adj.flat().length,112);
  for (let i=0;i<25;i++) {
    for (const j of e.adj[i]) assert(e.adj[j].includes(i));
    for (const [j,k] of e.jumps[i]) {
      assert(e.adj[i].includes(j) && e.adj[j].includes(k)); assert.equal(i+k,j*2);
    }
  }
  assert.equal(e.adj[12].length,8); assert.equal(e.adj[7].length,4);
});
test('opening, optional straight single capture, no hopping a tiger', () => {
  const start = e.initial();
  assert.equal(e.moves(start).length,21);
  const mid=e.move(start,-1,6);
  const after=e.move(mid,0,12);
  assert.equal(after.board[6],e.E);assert.equal(after.taken,1);
  assert(e.moves(mid).some(m=>m.from===0 && m.to===1 && m.over===-1));
  assert.throws(()=>e.move(start,0,6)); assert.throws(()=>e.move(mid,0,18));
});
test('placement transitions only after twentieth goat regardless of captures',()=>{
  const s=e.initial(); s.placed=19; s.taken=2;
  for(let i=0,left=17;i<25&&left;i++) if(!s.board[i]){s.board[i]=e.G;left--;}
  const placed=e.move(s,-1,23);
  assert.equal(placed.placed,20);
  assert(e.moves(placed,e.G).every(m=>m.from>=0&&m.over<0));
});
test('terminal tests include side to move for repetition',()=>{
  const s=e.initial();s.placed=20; s.taken=3;
  for(let i=0,left=17;i<25&&left;i++)if(!s.board[i]){s.board[i]=e.G;left--;}
  const h=e.key(s);
  assert.equal(e.outcome(s,[h,h,h]).winner,0);
  assert.equal(e.outcome({...s,turn:e.T},[h,h,h]),null);
  assert.equal(e.outcome({...s,taken:5}).winner,e.T);
  s.board=s.board.map(v=>v||e.G);s.turn=e.T;
  assert.equal(e.outcome(s).winner,e.G);
});
test('serial replay and malformed moves',()=>{
  const r=e.restore(e.initial(),[[-1,6],[0,12]]);
  assert.equal(r.at(-1).taken,1);assert.throws(()=>e.restore(e.initial(),[[-1,0]]));
});
require('../studies');
for(const [id,fixture] of Object.entries(globalThis.TerraceStudies)){
  test('reachable study, tactical computer and exact defence certificate: '+id,()=>{
    const start=e.restore(e.initial(),fixture.prefix).at(-1);
    const expectedWinner=start.turn;
    const chosen=e.choose(start,[e.key(start)],'ridge').move;
    assert.deepEqual([chosen.from,chosen.to],fixture.answer);
    const reply=e.next(start,chosen);
    if(['fork','branch'].includes(id)){
      assert.equal(e.outcome(reply),null);
      for(const defence of e.moves(reply)){
        const attack=e.next(reply,defence);
        assert(e.moves(attack).some(m=>e.outcome(e.next(attack,m))?.winner===expectedWinner));
      }
    }else assert.equal(e.outcome(reply).winner,expectedWinner);
  });
}

const oracle=require('../evidence/oracle.json').studies;
const analyze=require('../study-analysis');
const pair=m=>[m.from,m.to];
const sorted=moves=>moves.slice().sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
for(const [name,expect] of Object.entries(oracle)){
  test('study explorer matches independent Python oracle: '+name,()=>{
    const s=e.restore(e.initial(),globalThis.TerraceStudies[name].prefix).at(-1);
    const tree=analyze(s,expect.minimum_winning_plies);
    assert.deepEqual(sorted(tree.first.map(f=>pair(f.move))),sorted(expect.legal_first_moves));
    assert.deepEqual(sorted(tree.first.filter(f=>f.forced).map(f=>pair(f.move))),sorted(expect.winning_first_moves));
    for(const predicted of expect.defenses||[]){
      const first=tree.first.find(f=>String(pair(f.move))===String(predicted.first_move));
      assert.equal(first.replies.length,expect.defenses.length);
      const defence=first.replies.find(r=>String(pair(r.move))===String(predicted.defense));
      assert.deepEqual(sorted(defence.finishes.map(pair)),sorted(predicted.winning_replies));
    }
  });
}
