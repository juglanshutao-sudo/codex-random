// Second algorithm: collect the graph by depth; work backwards by complete layers.
const assert=require('node:assert/strict'),E=require('./engine.js'),Ink=require('./notation.js');
require('./puzzle-data.js');require('./study-data.js');
const key=s=>JSON.stringify([s.degree,s.faces]);
const reports={};
for(const [id,p] of Object.entries(PUZZLES)){
 const start=E.replay({format:'bud-1',n:p.n,moves:p.moves}).at(-1), layers=[new Map([[key(start),start]])];
 for(let i=0;i<layers.length;i++){
   const next=new Map();for(const s of layers[i].values()){
     for(const m of E.moves(s)){const t=E.advance(s,m);next.set(key(t),t);}
   }
   if(next.size)layers.push(next);
 }
 const values=new Map();
 for(const layer of layers.reverse())for(const [k,s] of layer){
   const replies=E.moves(s).map(m=>values.get(key(E.advance(s,m))));
   const forcing=replies.filter(r=>!r.wins);
   values.set(k,{wins:forcing.length>0,dist:!replies.length?0:1+(forcing.length?Math.min(...forcing.map(r=>r.dist)):Math.max(...replies.map(r=>r.dist)))});
 }
 assert.equal(STUDIES[id].length,E.moves(start).length);
 for(const sample of STUDIES[id]){
   let s=E.advance(start,sample.moves[0]);
   assert.equal(values.get(key(s)).dist,sample.moves.length-1);
   assert.equal(values.get(key(s)).wins,sample.winner===s.ply%2);
   for(const m of sample.moves.slice(1)){
     const next=E.advance(s,m);assert.equal(values.get(key(s)).dist,values.get(key(next)).dist+1);
     assert.notEqual(values.get(key(s)).wins,values.get(key(next)).wins);s=next;
   }
   assert.equal(E.moves(s).length,0);
   assert.equal(s.ply,sample.finish);assert.equal((s.ply-1)%2,sample.winner);
   s.faces.forEach((_,f)=>assert(Ink.faceLife(s,f).lives<2));
 }
 reports[id]={states:values.size,verifiedLines:STUDIES[id].length};
}
const a=require('./demos/divide-inside.json'),b=require('./demos/divide-outside.json'),s=E.replay(a)[2];
assert.deepEqual(a.moves.slice(0,2),b.moves.slice(0,2));assert.deepEqual({...a.moves[2],mask:0},b.moves[2]);
assert.equal(Ink.describe(s,a.moves[2]).route,'孤芽 A 进入面 03');assert.equal(Ink.describe(s,b.moves[2]).route,'孤芽 A 留在面 01');
const one=E.start(1);assert.equal(Ink.describe(one,E.moves(one)[0]).label,'分出面 02');
const two=E.start(2),join=E.moves(two).find(m=>m.a[0]!==m.b[0]);assert.equal(Ink.describe(two,join).label,'圈 1＋2 合圈');
console.log(JSON.stringify(reports,null,2));
