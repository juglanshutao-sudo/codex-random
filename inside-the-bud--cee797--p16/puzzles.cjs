const E=require('./engine.js'),fs=require('node:fs');
const split=(f,c,i,d,j,mask=0)=>({f,a:[c,i],b:[d,j],mask});
let seed=53012;const rnd=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
const memo=new Map();
function win(s){const key=JSON.stringify(s.faces);if(memo.has(key))return memo.get(key);
 const w=E.moves(s).some(m=>!win(E.advance(s,m)));memo.set(key,w);return w;}
const puzzles={};
for(let pass=0;pass<350 && Object.keys(puzzles).length<3;pass++){
 const n=pass%3===0?4:3;let s=E.start(n),seq=[];
 for(let i=0;i<3*n-1;i++){
 const ms=E.moves(s);if(!ms.length)break;
 if(s.ply>=2*n-4 && ms.length<60 && ms.length>=2) {
 const winning=ms.map(m=>!win(E.advance(s,m)));
 if(winning.includes(true)&&winning.includes(false)){
 const contrast=ms.some((m,j)=>ms.some((l,k)=>l.f===m.f && l.mask!==m.mask && JSON.stringify([l.a,l.b])===JSON.stringify([m.a,m.b]) && winning[j]!==winning[k]));
 const corners=ms.some((m,j)=>ms.some((l,k)=>l.f===m.f&&JSON.stringify(m)!==JSON.stringify(l)&&m.mask===l.mask&&m.a[0]===l.a[0]&&m.b[0]===l.b[0]&&s.faces[m.f][m.a[0]][m.a[1]]===s.faces[l.f][l.a[0]][l.a[1]]&&s.faces[m.f][m.b[0]][m.b[1]]===s.faces[l.f][l.b[0]][l.b[1]]&&winning[j]!==winning[k]));
 const immed=ms.some(m=>E.moves(E.advance(s,m)).length===0);
 const id=contrast?'divide':corners?'corner':immed?'last':'';
 if(id&&!puzzles[id])puzzles[id]={id,n,moves:seq.slice(),toWin:ms.filter((m,j)=>winning[j]),positions:s.faces};
 }}
 const m=ms[Math.floor(rnd()*ms.length)];s=E.advance(s,m);seq.push(m);
 }}
console.log(JSON.stringify(Object.fromEntries(Object.entries(puzzles).map(([k,p])=>[k,[p.n,p.moves.length,p.toWin.length,p.positions]]))));
fs.writeFileSync('demos/puzzles.json',JSON.stringify(puzzles,null,2)+'\n');
