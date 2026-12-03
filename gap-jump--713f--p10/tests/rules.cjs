const K=require('../engine.js');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const study=JSON.parse(fs.readFileSync(path.join(root,'demo/study-source.json')));
const packed=(size,base='opening',moves=[])=>({format:'konane/1',size,mode:'ai',base,moves});
for(const n of K.SIZES) {
  const open=K.start(n);
  assert.equal(K.legal(open).length,4);
  for(const m of K.legal(open)) {
    const next=K.play(open,m);
    assert(K.legal(next).every(([i])=>Math.abs(i%n-m[0]%n)+Math.abs(Math.floor(i/n)-Math.floor(m[0]/n))===1));
  }
  const r=packed(n);let board=open;
  for(let t=0;t<n*n;t++){
    let move=K.choose(board);
    if(!move) break;
    assert.deepEqual(K.choose(board),move);
    const earlier=board.cells.filter(Boolean).length;
    board=K.play(board,move);r.moves.push(move);
    assert.equal(earlier-board.cells.filter(Boolean).length,Math.max(1,K.captures(move,n)));
  }
  assert.equal(K.legal(board).length,0);
  assert.deepEqual(K.read(r).at(-1),board);
  console.log(n+'×'+n,'reproducible completed plies',r.moves.length,'winner',3-board.side);
  if(n===4) fs.writeFileSync(path.join(root,'demo/complete-4x4.json'),JSON.stringify(r,null,2)+'\n');
}
const base=K.base(6,'short-stop');
assert.deepEqual(base.cells,study.board);
for(const [move,winner,count] of [[study.short,1,7],[study.long,2,6]]) {
  let r=packed(6,'short-stop',[move]),s=K.play(base,move);
  while(K.legal(s).length){let m=K.choose(s);s=K.play(s,m);r.moves.push(m);}
  assert.equal(3-s.side,winner);assert.equal(r.moves.length,count);
  fs.writeFileSync(path.join(root,'demo/'+(winner===1?'short-win':'long-loss')+'.json'),JSON.stringify(r,null,2)+'\n');
  console.log(K.notation(move,6),count+' plies, winner',winner);
}
assert.throws(()=>K.read(packed(6,'short-stop',[[35,22]])),/第 1 手/);
assert.throws(()=>K.read(packed(6,'short-stop',[[35,34]])),/第 1 手/);
assert.throws(()=>K.read(packed(6,'opening',[[1,1]])),/第 1 手/);
assert.throws(()=>K.read(packed(5)),/尺寸/);
assert.throws(()=>K.read(packed(4,'unknown')),/起始/);
console.log('Rejected turning/diagonal, occupied destination, invalid opening and unknown size/base.');
