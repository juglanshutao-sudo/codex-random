import assert from 'node:assert/strict';
import {start,play,rebuild,legal,rng} from '../engine.mjs';
import {setup} from '../strategy.mjs';
import {compareMoves} from '../tactics.mjs';

// Separate boolean AND/OR oracle for each side. It checks reachability of a
// forced win within the horizon without using the product's scores or path choice.
function force(s,side,horizon){
  if(s.result)return s.result.winner===side;
  if(!horizon)return false;
  const subtree=legal(s).map(m=>force(play(s,m.d),side,horizon-1));
  return s.turn===side?subtree.some(Boolean):subtree.every(Boolean);
}
let positions=0,candidates=0,peak=0;const signs={win:0,loss:0,open:0};
function check(s) {
  const {moves,nodes}=compareMoves(s);peak=Math.max(peak,nodes);
  assert.equal(moves.length,legal(s).length);assert.deepEqual(compareMoves(s),{moves,nodes});assert.ok(nodes<=584);
  for(const a of moves) {
    const next=play(s,a.d),mine=force(next,s.turn,2),other=force(next,1-s.turn,2);
    assert.ok(!(mine&&other));assert.equal(Math.sign(a.value),mine?1:other?-1:0);
    assert.equal(a.line[0],a.d);assert.ok(a.line.length<=3);
    const end=a.line.reduce(play,s);
    if(a.value) {assert.equal(end.result.winner,a.value>0?s.turn:1-s.turn);assert.equal(Math.abs(a.value),10+(3-a.line.length));}
    else {assert.equal(end.result,null);assert.equal(a.line.length,3);}
    signs[mine?'win':other?'loss':'open']++;candidates++;
  }
  positions++;
}
for(let seed=0;seed<24;seed++){
  let s=rebuild(setup(seed%2?'finish':'midfield',seed)),r=rng(seed);
  for(let n=0;n<12&&!s.result;n++){
    check(s);const options=legal(s);s=play(s,options[Math.floor(r()*options.length)].d);
  }
}
const demo=rebuild(setup('finish',1));
const sample=compareMoves(demo);
assert.ok(sample.moves.find(m=>m.d===2).value>0);
assert.ok(sample.moves.some(m=>m.value===0));
assert.deepEqual(compareMoves(rebuild([0,0,0,3,0])),{moves:[],nodes:0});
assert.ok(signs.win&&signs.loss&&signs.open);
console.log(JSON.stringify({positions,candidates,peak,signs,demo:sample},null,2));
