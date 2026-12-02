import assert from 'node:assert/strict';
import {analyze,bite,coord,key,levels,replay,safeMoves,size,strategy,transpose,valid} from '../engine.mjs';
// Independent representation: a fixed 5-by-4 bitboard. A move clears its southeast mask.
const W=5,H=4,memo=new Map([[1,{win:false,plies:0}]]);
function oracle(mask){
  if(memo.has(mask)) return memo.get(mask);
  const children=[];
  for(let i=1;i<W*H;i++){
    if(!(mask&(1<<i))) continue;
    let removed=0;
    for(let j=i;j<W*H;j++) if(j%W>=i%W) removed|=1<<j;
    children.push(oracle(mask&~removed));
  }
  const losses=children.filter(c=>!c.win);
  const ans={win:losses.length>0,plies:1+(losses.length?Math.min(...losses.map(x=>x.plies)):Math.max(...children.map(x=>x.plies)))};
  memo.set(mask,ans);return ans;
}
let checked=0;
function enumerate(prefix,max){
  if(prefix.length){
    const mask=prefix.reduce((bits,width,i)=>bits|(((1<<width)-1)<<(i*W)),0);
    const a=analyze(prefix),expected=oracle(mask);
    assert.equal(a.win,expected.win);assert.equal(a.plies,expected.plies);
    if(a.move){const next=analyze(bite(prefix,a.move));assert.equal(next.win,!a.win);assert.equal(next.plies+1,a.plies);}
    assert.equal(analyze(transpose(prefix)).win,a.win);checked++;
  }
  if(prefix.length<H) for(let i=1;i<=max;i++) enumerate([...prefix,i],i);
}
enumerate([],W);
console.log('All '+checked+' Ferrers shapes in a 5 × 4 box match the independent bitboard outcome and distance oracle.');
function verify(cert){
  const visited=new Set();
  function walk(p){
    const id=key(p);if(visited.has(id))return;visited.add(id);
    const n=cert.nodes[id];assert(n);
    const legal=safeMoves(p);
    if(n.win){assert.equal(n.edges.length,1);assert(legal.some(m=>coord(m)===coord(n.edges[0].move)));}
    else assert.deepEqual(n.edges.map(e=>e.move),legal);
    for(const e of n.edges){
      const next=bite(p,e.move);assert.equal(key(next),e.to);assert.equal(cert.nodes[e.to].win,!n.win);walk(next);
    }
  }
  walk(cert.rows);assert.equal(visited.size,Object.keys(cert.nodes).length);
}
for(const level of levels){
  const a=analyze(level.rows);console.log(level.name,level.rows.join('/'),a.win?'win':'loss',a.move&&coord(a.move),'safe plies',a.plies);
  assert(a.win);verify(strategy(level.rows));
}
const start=performance.now(),maximum=analyze([8,8,8,8,8,8]);
console.log('Largest permitted bar',maximum,'ms (warm cache)',Math.round(performance.now()-start));
verify(strategy([8,8,8,8,8,8]));verify(strategy([3,2]));
assert.throws(()=>analyze(Array(20).fill(90)));assert.throws(()=>replay([2],[[0,1],[0,0]]));
assert.deepEqual(replay([2,2],[[0,0]]),[[2,2],[]]);assert(!valid([2,3]));assert.equal(size([1]),1);
// Reference families: square B2 leaves two equal arms, and each nonterminal arm
// bite has an exact mirror reply. Two-row adjacent lengths are losing.
const {patternNote}=await import('../proof-view.mjs');
let mirrorReplies=0;
for(let n=2;n<=6;n++){
  const square=Array(n).fill(n),arms=bite(square,[1,1]);
  assert.deepEqual(analyze(square).move,[1,1]);assert.match(patternNote(arms),/Mirror/);
  for(const [r,c] of safeMoves(arms)){
    const halved=bite(arms,[r,c]),restored=bite(halved,[c,r]);
    assert(analyze(halved).win);assert(!analyze(restored).win);mirrorReplies++;
  }
}
for(let n=2;n<=8;n++){
  assert(!analyze([n,n-1]).win);
  if(n>2)assert.match(patternNote([n,n-1]),/Two-row/);
}
console.log('5 square openings, '+mirrorReplies+' certified mirror replies, 7 two-row losing shapes.');
