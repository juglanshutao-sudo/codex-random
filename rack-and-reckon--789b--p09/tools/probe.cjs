const R=require('../engine.js');
const assert=require('node:assert/strict');
const sample = R.place(R.initial(), {start:0,pitch:2,dir:-1});
assert.deepEqual(R.find(R.initial(),sample.moves[0]).cells,[0,10,8]);
assert.equal(sample.scores[0],18);
const cases={};
let tactical=null, nodes=0;
function walk(s) {
  nodes++;
  if(R.reason(s)) {
    const kind=R.reason(s), sign=Math.sign(R.margin(s,0));
    if(!cases[kind]) cases[kind]={moves:s.moves,scores:s.scores,distances:R.distances(s)};
    if(!sign && !cases.draw) cases.draw={moves:s.moves,scores:s.scores,distances:R.distances(s)};
    return;
  }
  const moves=R.options(s);
  if(!tactical && s.moves.length===2) {
    const variants=moves.map(m=>{
      const next=R.place(s,m);
      const reply=R.computer(next);
      const end=reply ? R.place(next,reply) : next;
      return {move:R.key(m),now:R.distances(next)[s.turn],reply:reply?R.key(reply):null,final:end.scores,margin:R.margin(end,s.turn)};
    });
    const closest=Math.min(...variants.map(x=>x.now));
    const greedy=variants.filter(v=>v.now===closest).sort((a,b)=>b.margin-a.margin)[0];
    const strategic=variants.slice().sort((a,b)=>b.margin-a.margin)[0];
    if(greedy.margin<0 && strategic.margin>0 && strategic.now>greedy.now && greedy.reply)
      tactical={start:s.moves,initialScores:s.scores,greedy,strategic};
  }
  for(const m of moves) walk(R.place(s,m));
}
walk(R.initial());
assert.ok(cases.draw && cases['四手已落'] && cases['齿路锁死'] && tactical);
console.log(JSON.stringify({stage:0,nodes,wrapExample:{cells:[0,10,8],points:18},cases,tactical},null,2));
