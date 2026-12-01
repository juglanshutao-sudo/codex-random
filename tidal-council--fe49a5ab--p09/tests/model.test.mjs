import test from 'node:test';
import {beforeWatch,decisions,debrief} from '../decisions.mjs';
import assert from 'node:assert/strict';
import {begin,commit,preview,encode,restore,season,sum,tally,WATCHES} from '../model.mjs';
test('known starting position and tide-dependence',()=>{
  const game=begin(1847);
  assert.deepEqual([0,1,2].map(g=>preview(game,g).cost),[1,0,1]);
  assert.ok(preview(game,0).capacities[0]>preview(game,2).capacities[0]);
  assert.ok(preview(game,0).capacities[2]<preview(game,2).capacities[2]);
  assert.deepEqual(season(1847),season(1847));
  assert.notDeepEqual(season(1847),season(1848));
});
test('all reachable states conserve counts, enforce budget and replay from actions',()=>{
  const seen=new Set();
  function visit(game){
    const key=[game.log.length,game.crew,game.gate].join(',');
    if(seen.has(key)) return;
    seen.add(key);
    assert.deepEqual(restore(encode(game)),game);
    for(let g=0;g<3;g++){
      const r=preview(game,g);
      if (!r) {assert.throws(()=>commit(game,g)); continue;}
      const next=commit(game,g);
      assert.equal(next.crew,game.crew-r.cost);
      assert.equal(tally(next).saved,tally(game).saved+sum(r.sheltered));
      for(let i=0;i<3;i++) assert.equal(r.sheltered[i],Math.min(r.capacities[i],r.arrivals[i]));
      visit(next);
    }
  }
  visit(begin(1847));
  assert.ok(seen.size>50);
});
test('reject illegal seeds, expired turns, malformed and impossible saves',()=>{
  for(const seed of [-1,1000000,0.5,'1847',NaN]) assert.throws(()=>begin(seed));
  let game=begin(0);
  const first=commit(game,2);
  assert.equal(game.log.length,0);
  game=first;
  while(game.log.length < WATCHES) game=commit(game,2);
  assert.throws(()=>commit(game,2));
  for(const choices of [[0,2,0],Array(9).fill(1),[-1],[null]]) assert.throws(()=>restore({version:1,seed:0,choices}));
});

test('debrief reconciles all birds and uses only settings legal at that watch',()=>{
  let state=begin(1847);
  for(const gate of [2,0,1,1,1,1,1,1]) state=commit(state,gate);
  const {missed,highlight}=debrief(state);
  assert.equal(sum(missed),tally(state).total-tally(state).saved);
  assert.equal(decisions(state,3).before.crew,0);
  assert.deepEqual(decisions(state,3).options.map(Boolean),[false,true,false]);
  const {options,actual}=decisions(state,highlight.index);
  assert.equal(sum(options[highlight.gate].sheltered)-sum(actual.sheltered),highlight.gain);
  for(let i=0;i<8;i++){
    const {actual,options}=decisions(state,i);
    for(const r of options.filter(Boolean)) assert.ok(sum(r.sheltered)-sum(actual.sheltered)<=highlight.gain);
    assert.deepEqual(commit(beforeWatch(state,i),actual.gate).log,state.log.slice(0,i+1));
  }
  assert.throws(()=>beforeWatch(state,8));
});
