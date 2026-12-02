import assert from 'node:assert/strict';
import {levels} from '../levels.mjs';
import {branches, same, trace} from '../engine.mjs';
import {explore} from './explore.mjs';

const counts={关卡:0,可达局面:0,受检分岔:0,可达分岔:0,无解分岔:0,多条并列最短首闸的局面:0};
for(const level of levels){
  // Independent oracle: build reverse adjacency from unit-by-unit simulation,
  // then flood once from the target. No calls to the production shortest().
  const graph=explore(level), reverse=new Map();
  const step=(water,g)=>{
    const [from,to,type]=level.gates[g];
    const after=[...water];
    while(after[from]>0 && after[to]<level.cap[to] && (type==='泄' || after[from]-after[to]>=2)){
      after[from]--;after[to]++;
    }
    return same(after,water)?null:after;
  };
  for(const state of graph.keys()){
    for(let g=0;g<level.gates.length;g++){
      const next=step(state.split(',').map(Number),g);
      if(!next)continue;
      const id=next.join(',');
      if(!reverse.has(id))reverse.set(id,[]);
      reverse.get(id).push(state);
    }
  }
  const queue=[level.goal.join(',')], distances=new Map([[queue[0],0]]);
  for(let i=0;i<queue.length;i++){
    for(const parent of reverse.get(queue[i])??[]){
      if(distances.has(parent))continue;
      distances.set(parent,1+distances.get(queue[i]));queue.push(parent);
    }
  }
  for(const key of graph.keys()){
    const water=key.split(',').map(Number);
    const choices=branches(level,water,4);
    const legal=level.gates.map((_,g)=>g).filter(g=>step(water,g));
    assert.deepEqual(choices.map(c=>c.gate),same(water,level.goal)?[]:legal);
    counts.可达局面++;
    let optimalFirst=0;
    for(const c of choices){
      counts.受检分岔++;
      assert.deepEqual(c.after,step(water,c.gate));
      const nextKey=c.after.join(','), tailLength=distances.get(nextKey);
      if(tailLength===undefined){
        assert.equal(c.distance,null);assert.equal(c.tail,null);assert.equal(c.spare,null);
        counts.无解分岔++;
      }else{
        assert.equal(c.distance,tailLength+1);
        assert.equal(c.spare,4-c.distance);
        assert.equal(c.tail.length,tailLength);
        assert.deepEqual(trace({...level,start:c.after},c.tail).at(-1),level.goal);
        counts.可达分岔++;
        if(c.distance===distances.get(key))optimalFirst++;
      }
    }
    if(optimalFirst>1)counts.多条并列最短首闸的局面++;
  }
  counts.关卡++;
}
const trap = {cap:[4,4,4], start:[4,0,0], goal:[0,0,4], gates:[[0,1,'泄'],[0,2,'泄']]};
const [trapped,win] = branches(trap,trap.start,1);
assert.deepEqual([trapped.distance,trapped.spare,trapped.tail],[null,null,null]);
assert.deepEqual([win.distance,win.spare,win.tail],[1,0,[]]);
assert.deepEqual(branches(trap,trap.start,0),[]);
assert.ok(counts.多条并列最短首闸的局面>0);
counts.额外无解用例=1;
console.log(JSON.stringify(counts,null,2));
