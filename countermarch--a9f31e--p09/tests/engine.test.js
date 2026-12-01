const test=require('node:test');
const assert=require('node:assert/strict');
const E=require('../engine.js');
test('1-step king movement, occupation, board bounds and permanent flood',()=>{
  const s=E.initial();
  assert.deepEqual(E.legal(s).map(i=>E.names[i]),['B4','C4','D4','B3','D3','B2','C2','D2']);
  const n=E.step(s,E.names.indexOf('D4'));
  assert.equal(n.water[s.pos[0]],1); assert.equal(s.water[s.pos[0]],0);
  for(const name of ['C3','D4','A7','E5'])assert.throws(()=>E.step(n,E.names.indexOf(name)));
  const corner={...s,water:new Uint8Array(49),pos:[0,48]};
  assert.deepEqual(E.legal(corner),[1,7,8]);
});
test('deterministic adversarial search matches exhaustive terminal minimax',()=>{
  // Independent unpruned oracle on endgames from many reproducible games.
  function oracle(s){
    const moves=E.legal(s);
    if(!moves.length)return -10000+s.ply;
    return Math.max(...moves.map(to=>-oracle(E.step(s,to))));
  }
  let cases=0;
  for(const layout of Object.keys(E.layouts)){
    for(let seed=1;seed<=120;seed++){
      let rng=seed,s=E.initial(layout),states=[];
      while(E.legal(s).length){
        states.push(s);rng=(Math.imul(rng,1664525)+1013904223)>>>0;
        s=E.step(s,E.legal(s)[rng%E.legal(s).length]);
      }
      const endgame=states.findLast(candidate=>E.legal(candidate).length>=2&&candidate.water.reduce((n,i)=>n+i)>=39);
      if(!endgame)continue;
      const expected=oracle(endgame);
      const result=E.search(endgame,9);
      assert.equal(result.score,expected);
      assert.equal(-oracle(E.step(endgame,result.move)),expected);
      assert.deepEqual(result,E.search(endgame,9));cases++;
    }
  }
  assert(cases>=8,'enough distinct positions');console.log('Oracle comparisons:',cases);
});
test('checksum, grammar and legal reconstruction reject bad inputs',()=>{
  const code=E.encode('strait',3,[E.names.indexOf('D4')]);
  assert.equal(E.decode(code).states.at(-1).ply,1);
  assert.throws(()=>E.decode(code+'x'),/校验/);
  assert.throws(()=>E.decode(E.encode('strait',3,[0])),/第 1 手/);
  assert.throws(()=>E.decode(E.encode('toString',3,[])),/布局/);
  assert.throws(()=>E.decode(E.encode('strait',5,[])),/级别/);
  assert.throws(()=>E.decode('a'.repeat(281)),/长度/);
  assert.throws(()=>E.decode(null));
});
test('all review alternatives have exact independent three-ply scores and legal replies',()=>{
  for(const layout of Object.keys(E.layouts)){
    const s=E.initial(layout), rows=E.alternatives(s);
    assert.equal(rows.length,E.legal(s).length);
    assert.equal(rows[0].score,E.search(s,3).score);
    for(const row of rows){
      const child=E.step(s,row.move), exact=E.search(child,2);
      assert.equal(row.score,-exact.score);assert.equal(row.reply,exact.move);
      const end=row.reply===null?child:E.step(child,row.reply);
      assert.equal(row.ownExits,E.legal(end,s.turn).length);
      assert.equal(row.theirExits,E.legal(end,1-s.turn).length);
    }
  }
});
