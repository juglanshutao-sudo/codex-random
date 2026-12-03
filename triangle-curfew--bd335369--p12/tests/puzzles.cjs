'use strict';
const assert = require('node:assert/strict');
const engine = require('../engine.js'), puzzles = require('../puzzles.js');
// Independent oracle. String sets, direct three-combinations and signed terminal distance.
const edges=[]; const triples=[];
for(const a of 'ABCDEF') for(const b of 'ABCDEF') if(a<b){
  edges.push(a+b); for(const c of 'ABCDEF') if(b<c) triples.push([a+b,a+c,b+c]);
}
const closes = own => triples.some(sides=>sides.every(e=>own.has(e)));
function board(moves){ return [new Set(moves.filter((_,i)=>i%2===0)),new Set(moves.filter((_,i)=>i%2===1))]; }
let expanded = 0;
function values(moves){
  expanded++;
  const [red,teal]=board(moves), p=moves.length%2, own=p?teal:red;
  return edges.filter(e=>!red.has(e)&&!teal.has(e)).map(e=>{
    const next=[...moves,e];
    if(closes(new Set([...own,e]))) return {e,outcome:-(16-next.length)};
    return {e,outcome:-Math.max(...values(next).map(v=>v.outcome))};
  });
}
const results = puzzles.map(p=>{
  expanded=0;
  for(let i=1;i<=p.moves.length;i++) assert.ok(board(p.moves.slice(0,i)).every(s=>!closes(s)));
  const s=engine.replay(p.moves),oracle=values(p.moves);
  const candidates=oracle.map(v=>{
    const line=engine.variation(s,v.e);
    assert.equal((line.win?1:-1)*(16-p.moves.length-line.line.length),v.outcome);
    const terminal=engine.replay([...p.moves,...line.line]);assert.notEqual(terminal.lost,null);
    return {edge:v.e,win:line.win,plies:line.line.length,line:line.line,triangles:terminal.triangles};
  });
  const bestScore=Math.max(...oracle.map(v=>v.outcome));
  const best=oracle.filter(v=>v.outcome===bestScore).map(v=>v.e);
  assert.ok(best.includes(engine.best(s).line[0]));
  return {name:p.name,history:p.moves,independentNodes:expanded,optimal:best,candidates};
});
assert.deepEqual(results.map(r=>r.optimal),[['BD'],['EF'],['AC']]);
console.log(JSON.stringify(results,null,2));
