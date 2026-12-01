import assert from 'node:assert/strict';
import {directions, parse, replay, solve, tilt, won} from '../engine.mjs';
import {forecast} from '../scout.mjs';
import {levels} from '../levels.mjs';

// Independent clocked cellular oracle. All mobile fruit advance exactly one cell
// on each tick. A blocking dependency is eliminated if its occupant cannot go.
function clock(board, from, dir) {
  const {width:w, height:h, goals, cells} = board;
  const {x:dx,y:dy} = directions[dir];
  let state = from.slice();
  for (let tick=0; tick<=w+h; tick++) {
    const proposals = state.map(pos => {
      if (pos < 0) return null;
      const x=pos%w+dx, y=Math.floor(pos/w)+dy, dest=y*w+x;
      return x>=0 && x<w && y>=0 && y<h && cells[dest]!=='#' ? dest : null;
    });
    let updated=true;
    while (updated) {
      updated=false;
      for(let i=0;i<state.length;i++) {
        if(proposals[i]===null) continue;
        const j=state.indexOf(proposals[i]);
        if(j>=0 && proposals[j]===null) {proposals[i]=null; updated=true;}
      }
    }
    if(proposals.every(v=>v===null)) return state;
    state=state.map((p,i)=>proposals[i]===null?p:proposals[i]===goals[i]?-1:proposals[i]);
  }
  throw Error('nonterminating tilt');
}

const train=parse(['AB.ba']);
assert.deepEqual(tilt(train,train.start,'R').next, [-1,-1]);
const stacking=parse(['abAB.']);
assert.deepEqual(tilt(stacking,stacking.start,'R').next,[3,4]);
assert.deepEqual(tilt(stacking,[3,4],'R').next,[3,4]);
assert.equal(replay(train,'L',1),null);
assert.equal(replay(train,'RR',2),null);
assert.equal(replay(train,'X',1),null);
assert.equal(replay(train,'R',0),null);
assert.throws(()=>parse(['AAab']));
console.log('V0: simultaneous trains harvest in the same tilt; occupied frontier stops followers; no-op, invalid input and post-win routes rejected.');
for (const b of levels) {
  const queue=[b.start], seen=new Set([b.start.join()]); let checked=0;
  for(let i=0;i<queue.length;i++){
    for(const dir of Object.keys(directions)){
      const want=clock(b,queue[i],dir);
      assert.deepEqual(tilt(b,queue[i],dir).next,want, b.name+' '+dir);
      const preview=forecast(b,queue[i],dir);
      for(const item of preview.traces){
        const {id,to,distance,stop}=item;
        assert.equal(to,want[id]<0?b.goals[id]:want[id]);
        assert.equal(distance,Math.abs(to%b.width-item.from%b.width)+Math.abs(Math.floor(to/b.width)-Math.floor(item.from/b.width)));
        assert(stop, 'All predicted stops must have an explanation');
        if(want[id]<0) assert.equal(stop,'basket');
      }
      const key=want.join();
      if(!seen.has(key)){seen.add(key);queue.push(want);}
      checked++;
    }
  }
  const {path}=solve(b);
  assert.equal(path.length,b.par);
  assert.equal(solve(b,b.start,b.par-1).path,null);
  assert(won(replay(b,path,b.budget).at(-1)));
  let occupiedStops=0, simultaneous=0, state=b.start;
  for(const dir of path){
    const {next}=tilt(b,state,dir);
    if(next.filter((p,id)=>p!==state[id]).length>1) simultaneous++;
    if(state.some((p,id)=>p>=0 && tilt(b,state.map((v,j)=>j===id?v:-1),dir).next[id]!==next[id])) occupiedStops++;
    state=next;
  }
  assert(simultaneous>0);
  if(levels.indexOf(b)>=2) assert(occupiedStops>0);
  console.log(b.name+' | shortest '+path+' | budget '+b.budget+' | '+seen.size+' states | '+checked+' oracle transitions | '+occupiedStops+' occupancy-dependent tilts on this route');
}

console.log('V3: every forecast endpoint and distance agrees with the independent clock, including stationary and harvested fruit.');
