const assert=require('node:assert/strict');
const G=require('../engine.js');

// Independent evaluation: form undirected edges by scanning the right/bottom
// boundaries once. Compute all-pairs path lengths by Floyd–Warshall.
function oracle(s) {
  const n=25;
  const paths=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?0:Infinity));
  const edges=[];
  for(let i=0;i<n;i++) {
    const a=s.board[i];
    if(!a) continue;
    for(const [j,valid,mask,back] of [[i+1,i%5!==4,2,8],[i+5,i<20,4,1]]) {
      if(valid && (a.mask & mask) && (s.board[j]?.mask & back)) {
        edges.push([i,j]);paths[i][j]=paths[j][i]=1;
      }
    }
  }
  for(let k=0;k<n;k++) {
    if(!s.board[k])continue;
    for(let i=0;i<n;i++) {
      if(!Number.isFinite(paths[i][k])) continue;
      for(let j=0;j<n;j++) paths[i][j]=Math.min(paths[i][j],paths[i][k]+paths[k][j]);
    }
  }
  const reach=paths[12].map((d,i)=>Number.isFinite(d)?i:-1).filter(i=>i>=0);
  const fruit=reach.reduce((a,i)=>a+[0,3,1,2,1,1,6][s.board[i].face],0);
  const sites=reach.filter(i=>s.sites.includes(i)).length;
  const tips=reach.filter(i=>[1,6].includes(s.board[i].face)).length;
  const depth=Math.max(...reach.map(i=>paths[12][i]));
  const cycles=edges.filter(([i])=>reach.includes(i)).length+1-reach.length;
  const contracts=s.awards.reduce((a,b)=>a+b,0);
  return {fruit,sites,tips,depth,cycles,contracts,connected:reach.length,total:fruit+4*sites+3*cycles+contracts};
}
function moves(s) {
  const list=[];
  for(const face of G.pool(s)) {
    const masks=new Set();
    for(let rot=0;rot<4;rot++) {
      const mask=G.rotate(G.faces[face].mask,rot);
      if(masks.has(mask))continue;
      masks.add(mask);
      for(const pos of G.placeable(s,face,rot))list.push({face,rot,pos});
    }
  }
  return list;
}
function choose(s,policy) {
  let bestMove={rest:true},best=-Infinity;
  for(const m of moves(s)) {
    const ns=G.play(s,m), a=G.stats(ns);
    const front = new Set();
    ns.board.forEach((tile,i)=>{
      if(!tile) return;
      for(let d=0;d<4;d++) {
        const n=G.neighbor(i,d);
        if((tile.mask & 1<<d) && n>=0 && !ns.board[n]) front.add(n);
      }
    });
    const dist=(a,b)=>Math.abs(a%5-b%5)+Math.abs(Math.floor(a/5)-Math.floor(b/5));
    const near=ns.sites.filter(i=>!ns.board[i]).map(i=>Math.min(8,...[...front].map(p=>dist(i,p))));
    const rank=policy==='fruit'
      ? G.faces[m.face].fruit*100+a.total+ns.sap*0.05
      : a.sites*10+a.depth*2+a.cycles*7+a.contracts+a.fruit*0.45+ns.sap*0.2+Math.min(front.size,5)*1.4-near.reduce((x,y)=>x+y,0)*0.75;
    if(rank>best){best=rank;bestMove=m;}
  }
  return bestMove;
}
module.exports={oracle,moves};
if(require.main===module) {
const zero=G.start(0);
assert.deepEqual(zero,G.start(0));
assert.notDeepEqual(zero.plan,G.start(1).plan);
for(let m=1;m<16;m++) {
  let r=m; for(let i=0;i<4;i++)r=G.rotate(r,1);
  assert.equal(r,m);
}
assert.equal(G.fits(zero.board,13,8),true);
assert.equal(G.fits(zero.board,13,1),false);
assert.equal(G.fits(zero.board,0,6),false);
const boundary=zero.board.slice();boundary[3]={mask:4,face:1};
assert.equal(G.fits(boundary,8,1),true);
assert.equal(G.fits(boundary,3,1),false);
const edge=zero.board.slice();edge[1]={mask:8,face:1};
assert.equal(G.fits(edge,0,3),false);
const conflict=zero.board.slice();conflict[8]={mask:4,face:1};
assert.equal(G.fits(conflict,13,8),false);
assert.equal(G.fits(conflict,13,9),true);
// Rejuvenation spends one extra sap, preserves the rooted port and removes old fruit.
const renew=G.start(1601);
renew.board[13]={face:6,mask:8};
assert.ok(G.placeable(renew,3,1).includes(13));
assert.ok(!G.placeable(renew,3,0).includes(13));
assert.ok(!G.placeable({...renew,sap:0},3,1).includes(13));
const swapped=G.play(renew,{face:3,rot:1,pos:13});
assert.equal(swapped.sap,2);
assert.equal(G.stats(swapped).fruit,2);
assert.equal(G.stats(swapped).connected,2);
const loop=G.start(0);
for(const [i,mask,face] of [[13,12,2],[18,9,2],[17,3,2],[0,2,6],[1,8,6]])loop.board[i]={mask,face};
assert.deepEqual(G.stats(loop),oracle(loop));
assert.equal(G.stats(loop).cycles,1);
assert.equal(G.stats(loop).fruit,3);
assert.equal(G.stats(loop).depth,2);
assert.throws(()=>G.play(zero,{face:99,rot:0,pos:2}));
assert.throws(()=>G.replay(0,Array(13).fill({rest:true})));
let desert=zero;
for(let i=0;i<12;i++)desert=G.play(desert,{rest:true});
assert.equal(desert.sap,5);assert.deepEqual(desert.awards,[0,0,0,0]);
assert.throws(()=>G.play(desert,{rest:true}));
const all=[];
for(let seed=1;seed<=40;seed++) {
  const row={seed};
  for(const policy of ['fruit','network']) {
    let s=G.start(seed);
    for(let i=0;i<12;i++) {
      const before=JSON.stringify(s),m=choose(s,policy);
      const n=G.play(s,m);
      assert.equal(JSON.stringify(s),before);
      const ref=oracle(n);
      assert.deepEqual(G.stats(n),ref);
      assert.equal(ref.connected,n.board.filter(Boolean).length);
      if(n.turn%3===0) {
        const i=n.turn/3-1;
        const truth=[ref.fruit>=5,ref.sites>=1,ref.tips>=2,ref.depth>=4][i];
        assert.equal(n.awards[i],truth?[4,5,6,7][i]:0);
      }
      assert.equal(n.awards.length,Math.floor(n.turn/3));
      s=n;
    }
    assert.deepEqual(G.replay(seed,JSON.parse(JSON.stringify(s.log))),s);
    row[policy]=G.stats(s);
    if(seed===1) row[policy].moves=s.log;
  }
  all.push(row);
}
const summary={};
for(const key of ['fruit','sites','cycles','contracts','total']) {
  summary[key]=Object.fromEntries(['fruit','network'].map(policy=>[policy,all.reduce((a,b)=>a+b[policy][key],0)/all.length]));
}
const wins=Object.fromEntries(['fruit','network'].map(p=>[p,all.filter(x=>x[p].total>x[p==='fruit'?'network':'fruit'].total).length]));
assert.ok(all.some(x=>x.network.sites>x.fruit.sites && x.fruit.fruit>x.network.fruit));
assert.ok(wins.network);
console.log(JSON.stringify({seeds:'1..40',turnChecks:960,summary,wins,ties:40-wins.fruit-wins.network,examples:all.filter(r=>r.seed===1||r.seed===2)},null,2));

}
