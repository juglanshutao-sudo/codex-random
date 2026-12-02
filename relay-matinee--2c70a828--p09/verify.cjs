'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {stages,moves,step,trace,inspect,blank}=require('./core');
const recordings=['ULL','DDDRRR','UULLRRRR','UULLRRRRLLLL','UURRLLLLRRRR'];

// Independent BFS oracle uses only a map and a fixed ghost track. A vertex
// retains its time coordinate because an identical square can open later.
function solve(s,ghost) {
  let layer=new Map([[s.start,'']]);
  for(let tick=0;tick<s.limit;tick++){
    const next=new Map(), echo=ghost[Math.min(tick,ghost.length-1)];
    for(const [p,path] of layer){
      const pressed=[s.cells[p],s.cells[echo]];
      for(const [cmd,[dx,dy]] of Object.entries({W:moves.W,...moves})){
        const dest=p+dx+s.width*dy, tile=s.cells[dest];
        if(tile==='#' || (/[AB]/.test(tile)&&!pressed.includes(tile.toLowerCase())&&dest!==p)) continue;
        if(next.has(dest)) continue;
        if(dest===s.exit) return path+cmd;
        next.set(dest,path+cmd);
      }
    }
    layer=next;
  }
  return null;
}
const example=[];
for(const s of stages){
  const record=recordings[s.id], ghost=trace(s,record);
  const live=solve(s,ghost); assert(live);
  const state={...blank(s.id),phase:'live',record,live};
  assert(inspect(state).won);
  assert.equal(solve(s,[]),null);
  if(s.id>=2) for(const stationary of [s.cells.indexOf('a'),s.cells.indexOf('b')]){
    assert.equal(solve(s,[stationary]),null);
  }
  example.push(state);
  console.log(JSON.stringify({reel:s.id+1,record,live,liveBeats:live.length,solo:'unreachable',singleFixedPlate:s.id<2?'not applicable':'unreachable'}));
}
assert.throws(()=>inspect({...example[0],live:'RX'}));
assert.throws(()=>inspect({...example[0],live:example[0].live+'W'}));
assert.throws(()=>inspect({...blank(0),phase:'live'}));
assert.throws(()=>inspect({...blank(0),stage:'0'}));
const first=stages[0],door=first.cells.indexOf('A'), approach=door-1;
assert.equal(step(first,approach,'R',first.start),approach);
assert.equal(step(first,approach,'R',first.cells.indexOf('a')),door);
assert.equal(step(first,door,'W',first.start),door);
const fixture=JSON.parse(fs.readFileSync(__dirname+'/evidence/final-reel.json','utf8'));
assert.deepEqual(fixture,example.at(-1));
const finale=stages[4];
const ghost=trace(finale,fixture.record);
assert.notEqual(trace(finale,fixture.live.replaceAll('W',''),ghost).at(-1),finale.exit);
const noTail=trace(first,example[0].record).concat(Array(first.limit).fill(-1));
const delayed='W'+example[0].live;
assert.equal(trace(first,delayed,trace(first,example[0].record)).at(-1),first.exit);
assert.notEqual(trace(first,delayed,noTail).at(-1),first.exit);
console.log('Missing the timed plate window changes the final route. A replay whose echo vanishes at reel end cannot solve reel one with a delayed start.');
console.log('Door timing, standing in a closing gate, malformed tapes, all reels and saved reel verified.');
