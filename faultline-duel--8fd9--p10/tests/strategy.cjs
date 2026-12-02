// 根据整局 minimax 胜负（不用 SG）定位第一处失机，并逐一复查推荐刀后的所有应对。
const assert=require('node:assert/strict'), E=require('../engine.js');
let stateSeed=4593, games=0, mistaken=0, flawless=0, replies=0;
function draw(n) {
  stateSeed=(Math.imul(stateSeed,1664525)+1013904223)>>>0;
  return Math.floor(n*stateSeed/4294967296);
}
for(const [level,seed] of [[0,6],[0,27],[0,98],[1,73],[1,24],[2,109],[2,108],[2,999999]]) {
  const table=new Map();
  const opening=E.create(level,seed,'duo');
  function winner(g) {
    const k=g.moves.map(m=>m.r*32+m.x).sort((a,b)=>a-b).join();
    if(!table.has(k)) table.set(k,E.moves(g).some(m=>!winner(E.play(g,m.r,m.x))));
    return table.get(k);
  }
  for(let series=0;series<48;series++) {
    let g=opening, bad=-1, kept=-1;
    while(E.moves(g).length) {
      assert.equal(E.lesson(g),null);
      const all=E.moves(g),m=series===0?E.best(g):all[draw(all.length)],next=E.play(g,m.r,m.x);
      if(winner(g)) {
        if(winner(next) && bad===-1) bad=g.moves.length;
        if(!winner(next) && kept===-1) kept=g.moves.length;
      }
      g=next;
    }
    const snap=JSON.stringify(g), sample=E.lesson(g);
    assert.equal(sample.index,bad===-1?kept:bad);
    assert.equal(sample.missed,bad!==-1);
    assert.deepEqual(sample.before.moves,g.moves.slice(0,sample.index));
    assert.equal(sample.actual.r,g.moves[sample.index].r);assert.equal(sample.actual.x,g.moves[sample.index].x);
    const alt=E.play(sample.before,sample.alternative.r,sample.alternative.x);
    assert.equal(winner(alt),false);
    for(const m of E.moves(alt)) {
      const their=E.play(alt,m.r,m.x),answer=E.best(their);
      assert.equal(winner(their),true);
      assert.equal(winner(E.play(their,answer.r,answer.x)),false);
      replies++;
    }
    assert.equal(JSON.stringify(g),snap);
    if(bad===-1) flawless++;else mistaken++;
    games++;
  }
}
console.log('完整棋谱',games,'含失机',mistaken,'无失机',flawless,'已复验应对数',replies);
