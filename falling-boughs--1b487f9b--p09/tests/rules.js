const assert=require('node:assert/strict');
const {board,other,replay}=require('../game.js');
const levels=require('../levels.js');
const fs=require('node:fs');
function oracle(d,mask,skip=-1){
  const p=d.nodes.map((_,i)=>i),find=i=>p[i]===i?i:(p[i]=find(p[i]));
  const join=(i,j)=>{p[find(i)]=find(j);};
  d.roots.forEach(r=>join(r,d.roots[0]));
  d.links.forEach(([i,j],e)=>{if(e!==skip&&(mask>>e&1))join(i,j);});
  return d.links.reduce((out,[v],e)=>e!==skip&&(mask>>e&1)&&find(v)===find(d.roots[0])?out|(1<<e):out,0);
}
for(const d of levels){
 const b=board(d),cache=new Map();
 function wins(m,s){
   const key=m+':'+s;if(cache.has(key))return cache.get(key);
   const w=d.links.some((_,i)=>d.colors[i]===s&&(m>>i&1)&&!wins(oracle(d,m,i),other(s)));
   cache.set(key,w);return w;
 }
 const lengths=new Map();
 function distance(mask,side){
   const key=mask+':'+side;
   if(lengths.has(key))return lengths.get(key);
   const win=wins(mask,side),values=[];
   d.links.forEach((link,i)=>{
     if(d.colors[i]!==side||!(mask>>i&1))return;
     const next=oracle(d,mask,i),reply=other(side);
     if(wins(next,reply)!==win)values.push(1+distance(next,reply));
   });
   const result=values.length?(win?Math.min(...values):Math.max(...values)):0;
   lengths.set(key,result);return result;
 }
 let states=0,cuts=0;
 for(let mask=0;mask<=b.full;mask++){
   if(oracle(d,mask)!==mask)continue;
   states++;
   for(const side of ['B','R']){
     assert.equal(b.solve(mask,side).win,wins(mask,side));
     for(const e of b.legal(mask,side)){
       const plan=b.cut(mask,e.i,side),target=oracle(d,mask,e.i);
       const v=b.variation(mask,side,e.i),end=v.states.at(-1);
       assert.equal(v.states[1].mask,target);
       assert.equal(v.states.length-1,1+distance(target,other(side)));
       assert.equal(v.winner,wins(target,other(side))?other(side):side);
       assert.equal(b.legal(end.mask,end.side).length,0);
       v.states.slice(1).forEach((t,j)=>{
         const pre=v.states[j];
         assert.equal(d.colors[t.edge],pre.side);
         assert.equal(t.mask,oracle(d,pre.mask,t.edge));
         assert.equal(t.side,other(pre.side));
       });
       assert.equal(plan.next,target);assert.deepEqual(plan.fallen,b.edges.filter(v=>v.i!==e.i&&(mask>>v.i&1)&&!(target>>v.i&1)).map(v=>v.i));cuts++;
     }
   }
 }
 const openings=b.legal(b.full,'B').map(e=>e.key+(wins(oracle(d,b.full,e.i),'R')?'−':'+'));
 assert(openings.some(v=>v.endsWith('+'))&&openings.some(v=>v.endsWith('−')));
 console.log(d.name,states,'grounded masks',cuts,'cuts',openings.join(' '));
 assert.throws(()=>b.cut(b.full,99,'B'));assert.throws(()=>b.cut(b.full,0,other(b.edges[0].side)));
 assert.throws(()=>replay(b,'B',['?']));assert.throws(()=>replay(b,'X',[]));
 let side='B',m=b.full,seq=[];
 while(b.legal(m,side).length){const id=b.solve(m,side).i;seq.push(b.edges[id].key);m=b.cut(m,id,side).next;side=other(side);}
 const history=replay(b,'B',seq);assert.equal(history.at(-1).mask,m);assert.equal(history.at(-1).side,side);
 assert.throws(()=>replay(b,'B',[...seq,seq[0]]));
}
assert.throws(()=>board({...levels[0],roots:[-1]}));
assert.throws(()=>board({...levels[0],links:[[0,1],[2,3]],colors:'BR'}));
const record=JSON.parse(fs.readFileSync(require.resolve('../evidence/sample-record.json'),'utf8'));
const b=board(levels.find(v=>v.id===record.level)),turns=replay(b,record.first,record.moves);assert.equal(b.legal(turns.at(-1).mask,turns.at(-1).side).length,0);
console.log('OK illegal input, wrong side, disconnected start, terminal replay, real demo file.');

console.log('Every conditional variation matched an independent minimax winner, optimal length and legal terminal path.');
