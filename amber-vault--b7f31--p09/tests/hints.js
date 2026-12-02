const assert=require('node:assert/strict'), e=require('../engine.js'), specs=require('../chambers.js');
// Reference search keeps the turn in the key and explicitly expands each layer.
function shortest(room, start) {
  let layer=[start];
  for(let depth=0;layer.length;depth++){
    if(layer.some(s=>s.status==='won'))return depth;
    const frontier=new Map();
    for(const state of layer)for(const d of Object.keys(e.directions)){
      const next=e.step(room,state,d);
      if(next===state||!['active','won'].includes(next.status))continue;
      const key=JSON.stringify([next.keeper,next.amber,next.used,next.turn]);
      frontier.set(key,next);
    }
    layer=[...frontier.values()];
  }
  return null;
}
let checked=0;
for(const spec of specs){
  const room=e.build(spec), history=[e.initial(room)];
  for(;;){
    const state=history.at(-1), expected=shortest(room,state);
    if(state.status==='won'){assert.equal(e.advise(room,history),null);break;}
    const hint=e.advise(room,history);
    assert.equal(hint.rewind,0);assert.equal(hint.remaining,expected);
    const next=e.step(room,state,hint.direction);
    assert.equal(shortest(room,next),expected-1);
    history.push(next);checked++;
  }
}
const room=e.build(specs[0]), history=[e.initial(room)];
for(const d of 'URRRRULLL')history.push(e.step(room,history.at(-1),d));
for(const removed of [0,1]){
  const route=removed?history.slice(0,-removed):history;
  const hint=e.advise(room,route);
  assert.equal(hint.rewind,2-removed);
  for(let i=route.length-1;i>=route.length-hint.rewind;i--)assert.equal(shortest(room,route[i]),null);
  assert.equal(shortest(room,route[route.length-hint.rewind-1]),hint.remaining);
}
console.log('PASS: '+checked+' live hints match a time-expanded BFS; active dead end and terminal loss recover to nearest winnable turn.');
