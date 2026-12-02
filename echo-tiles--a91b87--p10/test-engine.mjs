import assert from 'node:assert/strict';
import {CHARTS,DIRECTIONS,act,start,step,echo} from './engine.mjs';

// Given the candidates and remaining budgets, choose a move that works
// for every possible observation. Never give the planner a true position.
function chartPolicy(chart) {
  const memo=new Map();
  function choose(ids, energy, pulses) {
    if (!ids.length || !energy) return null;
    const key=[ids.join(','),energy,pulses].join(':');
    if (memo.has(key)) return memo.get(key);
    const actions=pulses && ids.length>1?['pulse',...DIRECTIONS]:DIRECTIONS;
    for (const action of actions) {
      const groups=new Map();
      for (const id of ids) {
        const pulse=action==='pulse';
        const next=pulse?id:step(chart,id,action);
        if (next===chart.exit) continue;
        const obs=pulse?echo(chart,id).join():String(next===id);
        if (!groups.has(obs)) groups.set(obs,new Set());
        groups.get(obs).add(next);
      }
      if (groups.size===1 && [...groups.values()][0].size===ids.length &&
          ids.every(i=>[...groups.values()][0].has(i))) continue;
      if ([...groups.values()].every(group=>choose([...group].sort((a,b)=>a-b),energy-1,pulses-(action==='pulse')))) {
        memo.set(key,action); return action;
      }
    }
    memo.set(key,null);return null;
  }
  return choose;
}
for (const chart of CHARTS) {
  const choose=chartPolicy(chart);
  let limit=1;
  while(limit<=chart.energy && !choose(chart.launches,limit,chart.pulses)) limit++;
  assert.ok(limit<=chart.energy,chart.title);
  for (const launch of chart.launches) {
    let state=start(chart,launch);
    while(state.status==='active') {
      const action=choose(state.candidates,limit-state.log.length,state.pulses);
      assert.ok(action);
      state=act(chart,state,action);
      assert.ok(state.candidates.includes(state.pos));
    }
    assert.equal(state.status,'won');
    assert.strictEqual(act(chart,state,'pulse'),state);
  }
  let failed=start(chart,chart.launches[0]);
  for (let i=0;i<chart.energy;i++) failed=act(chart,failed,'N');
  assert.equal(failed.status,'lost');
  let empty=start(chart,chart.launches[0]);
  for(let i=0;i<chart.pulses;i++) empty=act(chart,empty,'pulse');
  assert.strictEqual(act(chart,empty,'pulse'),empty);
  console.log(chart.title+' | '+chart.launches.length+' launches won | minimax turns '+limit+' / '+chart.energy+' | loss, terminal guard, empty pulse passed');
}
