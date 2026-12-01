'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const G=require('./rules.js'),digest=data=>require('node:crypto').createHash('sha256').update(data).digest('hex');
function custom(rows,side='A'){
  const s={board:rows.join(''),side,ply:0,reason:'',passes:0,seen:new Map()};s.seen.set(side+s.board,1);return s;
}
function finish(record){
  let state=G.fresh(record.map,record.seed);
  while(!state.reason){
    const chosen=state.side==='A'?(G.legal(state.board,'A')[0]??null):G.search(state,record.seed).move;
    record.moves.push(chosen);
    const next=G.advance(state,chosen),index=state.side==='A'?0:1,unique=G.score(next.state.board);
    const before=G.score(state.board),delta=unique[index]-before[index];
    assert.equal(delta,next.effect.flips.length+(next.effect.type==='clone'?1:0));
    assert.equal(before[1-index]-unique[1-index],next.effect.flips.length);
    assert.deepEqual([...state.board].map(x=>x==='#'),[...next.state.board].map(x=>x==='#'));
    state=next.state;
    assert(state.ply<500,'fixture did not terminate');
  }
  assert.equal(G.replay(record).states.at(-1).board,state.board);
  return state;
}
const s=G.fresh(), options=G.legal(s.board,'A');
assert.equal(options.length,44);
const best=G.search(s);assert.deepEqual(best.move,[25,11]);assert.equal(best.value,-1);
assert(best.nodes>44);
const origin=s.board;
const action=G.advance(s,[25,11]);
assert.equal(action.effect.type,'jump');assert.deepEqual(action.effect.flips,[4,12]);
assert.equal(s.board,origin);assert.equal(action.state.board[25],'.');
const copy=G.advance(s,[8,7]);assert.equal(copy.state.board[8],'A');
assert.throws(()=>G.advance(s,null));
for(const m of [[8,16],[8,48],[0,1],[8,8],[-1,7],[1.3,7]])assert.throws(()=>G.advance(s,m));
let blocked=custom(['A######','#######','#######','###.###','#######','#######','######B']);
blocked=G.advance(blocked,null).state;assert.equal(blocked.reason,'');
blocked=G.advance(blocked,null).state;assert.equal(blocked.reason,'双方停着');
// Jump in from E2; only the immediate ring changes.
const withLaunch=custom(['.......','....A..','..BBB..','..B.B..','..BBB..','.......','B......']);
const eight=G.advance(withLaunch,[11,24]);assert.equal(eight.effect.flips.length,8);assert.equal(eight.state.board[42],'B');
let repeat=custom(['A......','.......','.......','.......','.......','.......','......B']);
for(let i=0;i<2;i++)for(const m of [[0,2],[48,46],[2,0],[46,48]])repeat=G.advance(repeat,m).state;
assert.equal(repeat.ply,8);assert.equal(repeat.reason,'局面三次重复');assert.throws(()=>G.advance(repeat,[0,2]));
const elimination=G.advance(custom(['AB.....','.......','.......','.......','.......','.......','.......']),[0,7]);
assert.equal(elimination.state.reason,'一方清空');
for(const obj of [{},{format:'crater-colony/1',moves:[]},{...G.create(),seed:4294967296},{...G.create(),moves:[null]},{...G.create(),map:'missing'}])assert.throws(()=>G.replay(obj));
for(const map of G.maps){
  const counts=new Set(),orientations=new Set();
  for(let seed=0;seed<8;seed++){
    const b=G.fresh(map.id,seed).board;counts.add(JSON.stringify(G.score(b)));orientations.add(b);
  }
  assert.equal(counts.size,1);
  const record=G.create(map.id,24),end=finish(record);
  console.log(map.id,'orientations',orientations.size,'plies',end.ply,'result',end.reason,G.score(end.board).join('-'),'board',digest(end.board).slice(0,20));
  if(map.id==='vesper'){
    const dest=path.join(__dirname,'samples','vesper-24.json');
    if(process.argv.includes('--write-sample'))fs.writeFileSync(dest,JSON.stringify(record,null,2)+'\n');
    assert.deepEqual(record,JSON.parse(fs.readFileSync(dest)));
  }
}
const baseRecord=G.create(),baseBefore=JSON.stringify(baseRecord),starting=G.fresh();
const actual=G.trial(starting,[25,11],0),alt=G.trial(starting,[25,31],0);
assert.deepEqual(G.score(actual.first.state.board),[5,2]);assert.deepEqual(G.score(actual.reply.state.board),[4,3]);
assert.deepEqual(G.score(alt.first.state.board),[6,2]);assert.deepEqual(G.score(alt.reply.state.board),[3,5]);
assert.deepEqual(alt.first.effect.flips.map(G.coord),['C4','E6']);
assert.deepEqual(alt.reply.effect.flips.map(G.coord),['C4','E4','D5']);
assert.equal(G.trial(custom(['AB.....','.......','.......','.......','.......','.......','.......']),[0,7],0).reply,null);
const passTrial=G.trial(custom(['A..####','...####','#######','#######','#######','#######','######B']),[0,1],0);
assert.equal(passTrial.answer,null);assert.equal(passTrial.reply.effect.type,'pass');
assert.equal(baseBefore,JSON.stringify(baseRecord));assert.equal(starting.seen.size,1);
console.log('Alternative E4>D5: immediate 6-2, reply 3-5; recorded E4>E2: 5-2, then 4-3. Terminal and forced-pass alternatives checked.');
console.log('44 legal source/destination pairs; minimax',best.move.join(' > '),'value',best.value,'nodes',best.nodes);
console.log('Clone, leap, eight adjacent only, pass, blocked pair, repetition, extinction, invalid import and full replay passed.');
