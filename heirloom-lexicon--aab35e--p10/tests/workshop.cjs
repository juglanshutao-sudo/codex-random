const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const G=require("../game.js");
const W=new Function("Ferry",fs.readFileSync(path.join(__dirname,"../workshop.js"),"utf8")+";return Workshop;")(G);
let experiments=0,receipts=0,improved=0,lost=0,equal=0,changedNames=0;
for (const p of [0,1]) for (const mode of Object.keys(G.modes)) for (const seed of [0,41,73,24680]) {
 const game=G.simulate(p,mode,seed), immutable=JSON.stringify(game);
 for(let g=0;g<3;g++) {
  const selection=W.settings(game,[[],[],[]],{event:g*4});
  const personal=game.rounds.map(r=>r.orders.map(o=>o.id));
  personal[g][0]=(selection.target+1)%12;
  assert.equal(W.settings(game,personal,{event:g*4}).chosen,personal[g][0]);
  for(const cut of selection.inside) for(const add of selection.outside){
   experiments++;
   const replay=W.replay(game,{g,cut,add});
   assert.equal(replay.length,3-g);
   let previous=game.archive[g];
   for(const [j,step] of replay.entries()){
    const gi=g+j, rounds=game.rounds[gi], base=seed+(gi+1)*3187;
    const ids=j===0?selection.inside.map(id=>id===cut?add:id):game.rounds[gi-1].next;
    assert.deepEqual(step.inherited,ids);
    const tags=G.packet(previous,ids), model=G.learn(p,mode,tags,base+77);
    let a=0,b=0;
    for(const [i,row] of step.receipts.entries()){
     receipts++;
     const order=rounds.orders[i];
     assert.equal(row.id,order.id); assert.equal(row.originalWord,order.word);
     assert.equal(row.replayWord,previous[row.id]);
     assert.equal(row.originalGuess,rounds.answers[i]);assert.equal(row.replaySeen,ids.includes(row.id));
     assert.equal(row.replayGuess,G.guess(previous[row.id],model,tags,base+i*717+11));
     a+=row.id===row.originalGuess?1:0; b+=row.id===row.replayGuess?1:0;
    }
    assert.deepEqual([step.originalHits,step.replayHits],[a,b]);
    if(b>a)improved++;else if(b<a)lost++;else equal++;
    previous=model.map(m=>m.word);assert.deepEqual(step.names,previous);
    assert.deepEqual(step.renamed,G.all.filter(id=>previous[id]!==game.archive[gi+1][id]));
    changedNames+=step.renamed.length;
   }
  }
 }
 assert.equal(JSON.stringify(game),immutable);
}
const game=G.simulate(1,"drift",73);
const selection=W.settings(game,[[],[],[]],{event:1,cut:1,add:0});
const history=W.replay(game,selection);
assert.deepEqual(history.map(h=>[h.originalHits,h.replayHits,h.renamed.length]),[[2,3,2],[3,3,1],[2,2,0]]);
assert.throws(()=>W.replay(game,{g:0,cut:1,add:1}));
console.log(JSON.stringify({experiments,receipts,improved,lost,equal,changedNames,demo:{port:1,mode:"drift",seed:73,selection,history}},null,2));
