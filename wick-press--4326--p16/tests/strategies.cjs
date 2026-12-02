"use strict";
const assert=require("node:assert/strict");
const game=require("../engine.js");
// Each root-to-leaf path is determined only by public scores. A full exact
// hit consumes one guess, including a last move with just one candidate.
function traverse(choose) {
  const histogram=[],solved=new Set();
  let outside=0,example=null;
  function walk(pool,depth,history) {
    const guess=choose(pool), buckets=new Map();
    if(!pool.includes(guess)){
      outside++;
      if(!example)example={history,remaining:pool.length,guess};
    }
    for(const code of pool){
      const mark=game.feedback(guess,code);
      if(mark===20){
        assert(!solved.has(code));solved.add(code);
        histogram[depth]=(histogram[depth]||0)+1;
      }else{
        if(!buckets.has(mark))buckets.set(mark,[]);
        buckets.get(mark).push(code);
      }
    }
    for(const [mark,next] of buckets){
      assert(next.length<pool.length,"strategy failed to narrow pool");
      walk(next,depth+1,[...history,{guess,exact:Math.floor(mark/5),near:mark%5}]);
    }
  }
  walk(game.codes,1,[]);
  assert.equal(solved.size,1296);
  const dist=Array.from({length:histogram.length-1},(_,i)=>histogram[i+1]||0);
  return {depthCounts:dist,max:dist.length,mean:dist.reduce((s,n,i)=>s+n*(i+1),0)/solved.size,aboveEight:dist.slice(8).reduce((s,n)=>s+n,0),outsideNodes:outside,firstOutside:example};
}
const results={
  firstCandidate:traverse(pool=>pool.length===1296?"1122":pool[0]),
  candidateMinimax:traverse(game.candidateHint),
  allProbeMinimax:traverse(game.hint)
};
console.log(JSON.stringify(results,null,2));
assert.equal(results.allProbeMinimax.max,5);
assert(results.allProbeMinimax.max<results.candidateMinimax.max);
