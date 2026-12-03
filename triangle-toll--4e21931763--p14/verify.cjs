"use strict";
const assert=require("node:assert/strict");
const G=require("./engine.js");
// Independently enumerate unit faces as triples of mutually adjacent points.
const adjacent=(a,b)=>Math.max(Math.abs(a.r-b.r),Math.abs(a.c-b.c),Math.abs((a.r-a.c)-(b.r-b.c)))===1;
function triangles(points) {
  const result=[];
  points.forEach((a,i)=>points.slice(0,i).forEach((b,j)=>{
    if(adjacent(a,b)) points.slice(0,j).forEach((c,k)=>{
      if(adjacent(b,c)&&adjacent(c,a)) result.push([i,j,k]);
    });
  }));
  return result;
}
function count(board,faces) {
  return faces.filter(f=>f.every(k=>board[k]>=0)&&new Set(f.map(k=>board[k])).size===3).length;
}
const histogram={};
for(const n of [4,5,6,7]) {
  const s=G.setup(n),{points,inner}=s.g, faces=triangles(points);
  assert.equal(faces.length,n*n);
  assert.equal(count(s.board,faces),0);
  for(const {r,c,color} of points){
    if(c===0) assert.ok(color===0||color===1);
    if(c===r) assert.ok(color===0||color===2);
    if(r===n) assert.ok(color===1||color===2);
  }
  if(n>5) continue;
  const tally={};
  for(let code=0;code<3**inner.length;code++) {
    let v=code;
    const x=G.setup(n);
    for(const k of inner) {
      const color=v%3; v=Math.floor(v/3);
      G.apply(x,{k,color,offer:[color,(color+1)%3],seal:false});
    }
    const total=count(x.board,faces);
    assert.equal(total%2,1);
    assert.equal(x.scores[0]+x.scores[1],total);
    tally[total]=(tally[total]??0)+1;
  }
  histogram[n]=tally;
}
// Separate full-tree reference on n=4, without transpositions: count complete
// faces before/after, maximize individual action, minimize each allowed reply.
const fresh=G.setup(4), fs=triangles(fresh.g.points);
let comparisons=0;
function oracle(s){
  if(s.moves.length===s.g.inner.length) return 0;
  const p=s.moves.length%2, routes=[];
  for(const k of s.g.inner.filter(i=>s.board[i]<0)) {
    const offers=[[0,1],[1,2],[2,0]];
    if(s.seals[p]) offers.push([0],[1],[2]);
    for(const offer of offers){
      let worst=Infinity;
      for(const color of offer){
        const next=G.load(G.record(s,"local"));
        G.apply(next,{k,color,offer,seal:offer.length===1});
        worst=Math.min(worst,count(next.board,fs)-count(s.board,fs)-oracle(next));
      }
      routes.push(worst);
    }
  }
  const v=Math.max(...routes);
  assert.equal(G.analyze(s).actions[0].score,v);
  comparisons++;
  return v;
}
const small=oracle(fresh);
const normal=G.setup(5), analysis=G.analyze(normal);
const choice=analysis.actions.find(a=>!a.seal && a.replies[0]!==a.replies[1]);
assert.ok(choice);
let witness;
function path(s) {
  if(witness) return;
  const p=s.moves.length%2, diff=s.scores[p]-s.scores[1-p], actions=G.analyze(s).actions;
  if(!actions.length) return;
  const sealed=actions.find(a=>a.seal), ordinary=actions.find(a=>!a.seal);
  if(sealed && sealed.score+diff>0 && ordinary.score+diff<0 && s.moves.length>=3) {
    witness={record:G.record(s,"local"),scores:s.scores,player:p,seal:sealed,ordinary}; return;
  }
  const seen=new Set();
  for(const a of actions) for(const color of a.offer) {
    const key=[a.k,color,a.seal].join();
    if(seen.has(key)||witness) continue;
    seen.add(key);
    const next=G.load(G.record(s,"local"));
    G.apply(next,{...a,color});path(next);
  }
}
path(normal);assert.ok(witness);
assert.throws(()=>G.apply(fresh,{k:fresh.g.inner[0],color:1,offer:[1,1],seal:false}));
const output={full_colorings:histogram,small_exact_value:small,independent_tree_comparisons:comparisons,n5_exact_value:analysis.actions[0].score,n5_cached_states:analysis.states,offer_choice:choice,seal_witness:witness};
console.log(JSON.stringify(output,null,2));
