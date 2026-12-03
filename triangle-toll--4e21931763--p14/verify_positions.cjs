"use strict";
const G=require("./engine.js"), assert=require("node:assert/strict");
const examples=[
  {opening:[[4,0],[7,0],[8,2]],k:13,expected:[-1,1]},
  {opening:[[4,0],[7,0],[11,0]],k:8,expected:[1,-1]}
];
const results=examples.map(({opening,k,expected})=>{
  const game=G.setup(5);
  opening.forEach(([k,color])=>G.apply(game,{k,color,offer:[0,color===2?2:1],seal:false}));
  const offer=[0,2], replies=G.analyze(game).actions.find(a=>a.k===k && !a.seal && a.offer.join()===offer.join()).replies;
  const immediate=offer.map(c=>G.gainFaces(game.g,game.board,k,c).length);
  assert.deepEqual(immediate,[0,0]);assert.deepEqual(replies,expected);
  const p=game.moves.length%2, gap=game.scores[p]-game.scores[1-p];
  return {opening:G.record(game,"local"),scores:game.scores,proposal:game.g.points[k].label,offer,immediate,future_margin:replies,final_margin:replies.map(v=>v+gap)};
});
console.log(JSON.stringify(results,null,2));
