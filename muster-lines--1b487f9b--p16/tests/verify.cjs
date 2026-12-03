'use strict';
const assert=require('node:assert/strict'),E=require('../engine'),G=require('../game');
function brute(s,p){
 const out=[];if(s.board[p]!==s.turn)return out;
 for(let q=0;q<64;q++){
  let dx=q%8-p%8,dy=(q>>3)-(p>>3);
  if(q===p||s.board[q]===s.turn||q===s.mark||dx&&dy&&Math.abs(dx)!==Math.abs(dy))continue;
  const x=Math.sign(dx),y=Math.sign(dy),n=Math.max(Math.abs(dx),Math.abs(dy));let count=0,blocked=false;
  for(let k=0;k<64;k++){
   let i=k%8-p%8,j=(k>>3)-(p>>3);if(i*y!==j*x)continue;
   count+=Number(Boolean(s.board[k])||k===s.mark);
   const dist=i*x||j*y;if(dist>0&&dist<n&&s.board[k]===3-s.turn)blocked=true;
  }if(n===count&&!blocked)out.push(q);
 }return out;
}
let r=430552;const rand=max=>((r=(Math.imul(r,1664525)+1013904223)>>>0)%max);
let total=0;for(let i=0;i<150;i++){
 const s=E.initial();s.board=s.board.map(()=>rand(5)%3);s.mark=rand(64);s.board[s.mark]=0;s.turn=i%2+1;
 for(let p=0;p<64;p++){
  let a=E.moves(s,p).map(m=>m.to).sort((a,b)=>a-b),b=brute(s,p);assert.deepEqual(a,b);total+=a.length;
  let t={...s,turn:3-s.turn,board:s.board.slice().reverse().map(n=>n?3-n:0),mark:63-s.mark,rights:s.rights.slice().reverse()};
  assert.deepEqual(E.moves(t,63-p).map(m=>63-m.to).sort((a,b)=>a-b),b);
 }
}
console.log('逐目标独立枚举及旋转换色对照 150 盘 × 64 格；合法目标',total);
let s=E.setup('a8 a6','a5 h1','d4');assert.equal(E.count(s,E.square('a8'),1),3);
assert(E.moves(s,E.square('a8')).some(m=>m.to===E.square('a5')));s=E.setup('a8 h2','a6 a5','d4');assert(!E.moves(s,E.square('a8')).some(m=>m.to===E.square('a5')));
s=E.setup('a8 b5','h1 h3','a7');assert(E.moves(s,E.square('a8')).some(m=>m.to===E.square('a6')));
s=E.setup('a8 b5','h1 h3','a6');assert(!E.moves(s,E.square('a8')).some(m=>m.to===s.mark));
for(const id of ['single','trap','beacon']){const g=G.session(id);assert(!E.outcome(g.positions[0]));}
let g=G.session('single');G.apply(g,E.square('c4'),E.square('f4'),true,123);assert.equal(g.results[1].winner,1);assert.deepEqual(G.pack(G.unpack(G.pack(g))),G.pack(g));assert.throws(()=>G.apply(g,0,1,false));let bad=G.pack(g);bad.final={...bad.final,mark:1};assert.throws(()=>G.unpack(bad));
g=G.session('trap');G.apply(g,E.square('e7'),E.square('g5'),false);assert.equal(g.results[1].winner,2);
s=E.setup('a8 d4','a6 h2','c2');let capture=E.moves(s,E.square('a8')).find(m=>m.to===E.square('a6'));assert(capture);let t=E.advance(s,capture);assert.equal(E.outcome(t).winner,2);
s=E.setup('a8 a7','h1 h2');assert.deepEqual(E.outcome(s),{winner:0,why:'同时合队'});
s=E.initial();s.board=s.board.map((_,i)=>1+(i%2));s.board[s.mark]=0;assert.equal(E.outcome(s).why,'无合法着');
let k=E.key(s);for(let z of [{...s,turn:2},{...s,mark:3},{...s,rights:[false,true]}])assert.notEqual(k,E.key(z));
g=G.session('beacon');let m=E.moves(g.positions[0],E.square('e4')).find(m=>m.to===E.square('e7'));console.log('关掉航道',G.compare(g.positions[0],m));
const wins=s=>E.all(s).filter(m=>E.outcome(E.advance(s,m))?.winner===s.turn).map(G.moveKey);
assert.deepEqual(wins(E.advance(g.positions[0],m)),['c7→c3']);assert.deepEqual(wins(E.advance(g.positions[0],m,true)),[]);
G.apply(g,m.from,m.to,true);let reply=E.all(g.positions[1])[0];G.apply(g,reply.from,reply.to,false);if(!g.results.at(-1)){let a=E.all(g.positions.at(-1))[0];assert.throws(()=>G.apply(g,a.from,a.to,true))}
g=G.session();const home=g.positions[0];
function cycle(){
 for(const a of E.all(home)){const x=E.advance(home,a);if(home.board[a.to])continue;
 for(const b of E.all(x)){if(x.board[b.to])continue;const y=E.advance(x,b);
 const c=E.moves(y,a.to).find(m=>m.to===a.from);if(!c)continue;const z=E.advance(y,c);const d=E.moves(z,b.to).find(m=>m.to===b.from);if(d&&E.key(E.advance(z,d))===E.key(home))return [a,b,c,d]}}
}
let loop=cycle();assert(loop);for(const a of [...loop,...loop])G.apply(g,a.from,a.to,false);assert.equal(g.results.at(-1).why,'三次同局');assert.deepEqual(G.pack(G.unpack(G.pack(g))),G.pack(g));
console.log('三现循环',loop.map(G.moveKey).join(' '),'；同时连通、无着、重复含权、单子、越己越标与禁越敌通过');
g=G.session();while(!g.results.at(-1)&&g.actions.length<160){let m=G.choose(g);assert(m);G.apply(g,m.from,m.to,m.shift)}
assert(g.results.at(-1));assert.deepEqual(G.pack(G.unpack(G.pack(g))),G.pack(g));console.log('标准开局双方定深搜索',g.actions.length,'手',g.results.at(-1),g.actions.map((m,i)=>m.shift?i+1:null).filter(Boolean));
if(process.argv[2])require('node:fs').writeFileSync(process.argv[2],JSON.stringify(G.pack(g),null,2)+'\n');
