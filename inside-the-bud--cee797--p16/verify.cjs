const assert=require('node:assert/strict'), E=require('./engine.js');
function inspect(s) {
  const m=s.ply;
  assert.equal(s.degree.length,s.n+m);
  assert.equal(s.degree.reduce((a,b)=>a+b,0),4*m);
  assert.equal(s.degree.reduce((a,d)=>a+3-d,0),3*s.n-m);
  const sites=Array(s.degree.length).fill(0), parent=sites.map((_,i)=>i);
  function root(i){while(parent[i]!==i)i=parent[i];return i;}
  for(const f of s.faces) for(const r of f) for(let i=0;i<r.length;i++){
    sites[r[i]]++;parent[root(r[i])]=root(r[(i+1)%r.length]);
  }
  assert.deepEqual(sites,s.degree.map(d=>Math.max(1,d)));
  assert.equal(s.degree.length-2*m+s.faces.length,1+new Set(parent.map((_,i)=>root(i))).size);
  s.faces.forEach((_,i)=>assert.equal(E.viable(s,i),E.moves(s,i).length>0));
}
function enumerate(n) {
  const raw={positions:0,leaves:{},firstPlayerWins:false,maxOptions:0};
  function visit(s) {
    inspect(s);raw.positions++;const ms=E.moves(s);raw.maxOptions=Math.max(raw.maxOptions,ms.length);
    if(!ms.length)raw.leaves[s.ply]=(raw.leaves[s.ply]||0)+1;
    let win=false;for(const m of ms){if(!visit(E.advance(s,m)))win=true;}return win;
  }
  raw.firstPlayerWins=visit(E.start(n));return raw;
}
const result={one:enumerate(1),two:enumerate(2),randomGames:0};
assert.equal(result.one.firstPlayerWins,false);assert.equal(result.two.firstPlayerWins,false);
let seed=173321;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
for(let n=3;n<=6;n++) for(let g=0;g<55;g++) {
  let s=E.start(n);const book={format:'bud-1',n,moves:[]};let ms;
  while((ms=E.moves(s)).length) {const m=ms[Math.floor(rnd()*ms.length)];book.moves.push(m);s=E.advance(s,m);inspect(s);}
  assert(s.ply>=2*n && s.ply<=3*n-1);
  assert.deepEqual(E.replay(JSON.parse(JSON.stringify(book))).at(-1),s); result.randomGames++;
}
function cut(a,b,mask=0,f=0){return {a,b,f,mask}}
const outside=E.advance(E.start(2),cut([0,0],[0,0]));
const inside=E.advance(E.start(2),cut([0,0],[0,0],1));
assert.equal(outside.faces[0].length,2);assert.equal(inside.faces[1].length,2);
const bridge=E.advance(E.start(2),cut([0,0],[1,0]));assert.deepEqual(bridge.faces,[[[0,2,1,2]]]);
assert.equal(E.corners(bridge,0).filter(p=>p.v===2).length,2);
assert.throws(()=>E.advance(bridge,cut([0,1],[0,3]))); // C has one spare end, two corners.
assert.throws(()=>E.advance(bridge,cut([1,0],[1,0])));
console.log(JSON.stringify(result,null,2));
