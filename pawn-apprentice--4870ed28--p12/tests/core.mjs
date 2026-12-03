import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as e from '../engine.mjs';
const {START,HUMAN,BOT}=e;
// Independent generator uses source/destination pairs, target coordinates and distance.
function successors(board,side) {
  if ([...board.slice(0,3)].includes('r') || [...board.slice(-3)].includes('b')) return [];
  const result=[];
  for(let a=0;a<9;a++) for(let b=0;b<9;b++) {
    if(board[a]!==side || Math.floor(b/3)-Math.floor(a/3)!==(side==='r'?-1:1))continue;
    const delta=Math.abs(a%3-b%3);
    if(!((!delta && board[b]==='.') || (delta===1 && board[b]===e.other(side))))continue;
    const next=[...board];next[b]=side;next[a]='.';
    result.push({move:[a,b],next:next.join('')});
  }
  return result;
}
test('全树逐局面对齐独立走法、胜负、最优终局距离；固定可达数',()=>{
  const cache=new Map();let terminals=0;
  function check(board,side) {
    const key=board+side;if(cache.has(key))return cache.get(key);
    const children=successors(board,side);
    const values=children.map(c=>-check(c.next,e.other(side)));
    // Positive scores win sooner, negative scores postpone loss. Terminal is -100.
    const best=values.length?Math.max(...values):-100;
    const score=values.length?best-Math.sign(best):best;
    const actual=e.oracle(board,side);
    assert.equal(actual.win,score>0);assert.equal(actual.plies,100-Math.abs(score));
    assert.deepEqual(actual.options.map(o=>o.move),children.map(c=>c.move));
    if(!children.length)terminals++;
    cache.set(key,score);return score;
  }
  assert.equal(check(START,HUMAN),-94);
  assert.equal(cache.size,135);assert.equal(terminals,65);assert.equal(e.boxes.length,19);
  assert.deepEqual(e.oracle(START,HUMAN).options.map(x=>[x.win,x.plies]),[[false,4],[false,6],[false,4]]);
});
test('终局分支与无空格直吃、禁止横行',()=>{
  assert.equal(e.ending('r.b...r..',BOT).reason,'突破底线');
  assert.equal(e.ending('....r....',BOT).reason,'吃光对手');
  assert.deepEqual(e.ending('b..r.....',HUMAN),{winner:BOT,reason:'对手无路可走'});
  assert.deepEqual(e.moves('b..r.....',HUMAN),[]);
});
test('种子、真实剔珠、同种重赛以及复制后逐帧还原',()=>{
  const g=e.newGame(1962),mem={};
  e.advance(g,mem,[7,4]);assert.deepEqual(g.log[1].move,[2,5]);
  e.advance(g,mem,[4,0]);assert.deepEqual(g.result,{winner:HUMAN,reason:'突破底线'});
  const p=g.penalty;assert.equal(p.ply,2);assert.deepEqual(mem[p.key],[p.token]);
  const replay=JSON.parse(JSON.stringify(g));assert.equal(e.frame(replay,1),g.log[1].before);
  assert.equal(e.frame(replay,3),g.board);
  const next=e.newGame(1962);e.advance(next,mem,[7,4]);
  assert.notDeepEqual(next.log[1].move,p.move);
  assert.equal(g.log[1].decision.beads.find(b=>b.token===p.token).present,true);
  assert.equal(e.beads(p.board,mem).find(b=>b.token===p.token).present,false);
  const bad=structuredClone(g);assert.throws(()=>e.advance(bad,mem,[7,4]));assert.deepEqual(bad,g);
});
test('输局回溯至空盒之前；获胜保留全部珠子',()=>{
  const warm=e.newGame(1962),mem={};e.advance(warm,mem,[6,3]);
  const target=e.apply(warm.board,[7,4]),key=e.boxFor(target).key;
  mem[key]=e.beads(target,mem).map(i=>i.token);
  e.advance(warm,mem,[7,4]);
  assert.equal(warm.emptyBox,target);assert.equal(warm.penalty.ply,2);
  assert.equal(warm.result.winner,HUMAN);assert.ok(mem[warm.penalty.key].includes(warm.penalty.token));
  const g=e.newGame(1962),clean={};e.advance(g,clean,[6,3]);e.advance(g,clean,[7,3]);
  assert.equal(g.result.winner,BOT);assert.deepEqual(clean,{});
});
test('镜像局面共享惩罚，同一棋盒的合法坐标正确翻回',()=>{
  const left=e.apply(START,[6,3]),right=e.mirror(left);
  const a=e.draw(left,{},1962),b=e.draw(right,{},1962);
  assert.deepEqual(a.move,e.mirrorMove(b.move));assert.equal(a.token,b.token);assert.equal(a.key,b.key);
  const mem={[a.key]:[a.token]};assert.ok(!e.beads(right,mem).find(x=>x.token===b.token).present);
});

import {memoryAt,lossBalance,policyForOpening} from '../policy.mjs';
test('V1 原始档案可恢复两个时点与本局学后余额，未来剔珠不改变旧证据',()=>{
  const g=e.newGame(1962),mem={};e.advance(g,mem,[7,4]);e.advance(g,mem,[4,0]);
  const history=[JSON.parse(JSON.stringify(g))];
  assert.deepEqual(memoryAt(history,0),{});
  assert.deepEqual(memoryAt(history,1),mem);
  assert.throws(()=>memoryAt(history,2));
  assert.deepEqual(lossBalance(history[0]),{before:4,after:3,total:4});
  const m=memoryAt(history,1);m[g.penalty.key].push('xy');
  assert.deepEqual(lossBalance(history[0]),{before:4,after:3,total:4});
  assert.deepEqual(memoryAt(history,1),mem);
});
test('均匀抽珠与红方最佳应对的精确胜算，局部训练只改变相关开局',()=>{
  const g=e.newGame(1962),mem={};e.advance(g,mem,[7,4]);e.advance(g,mem,[4,0]);
  const middle=[7,4],side=[6,3];
  assert.deepEqual(policyForOpening({},middle).probability,{n:1,d:8});
  assert.deepEqual(policyForOpening(mem,middle).probability,{n:1,d:6});
  assert.deepEqual(policyForOpening(mem,side).probability,{n:2,d:9});
  assert.deepEqual(policyForOpening({},side).probability,policyForOpening(mem,side).probability);
  const model=policyForOpening(mem,middle);
  assert.equal(model.rows.filter(x=>x.present && x.canForceWin).length,2);
  assert.equal(model.rows.filter(x=>x.present).length,3);
});
test('模型的边界：所有开局应手为空即认输，保胜局面只留可胜着则各开局保胜',()=>{
  const good={},empty={};
  for (const key of e.boxes) {
    const candidates=e.beads(key,{});
    empty[key]=candidates.map(x=>x.token);
    const sol=e.oracle(key,BOT);
    if(sol.win)good[key]=candidates.filter(x=>!sol.options.find(o=>o.move.join()===x.move.join()).win).map(x=>x.token);
  }
  for(const m of e.moves(START,HUMAN)) {
    assert.deepEqual(policyForOpening(empty,m).probability,{n:0,d:1});
    assert.deepEqual(policyForOpening(good,m).probability,{n:1,d:1});
  }
});
