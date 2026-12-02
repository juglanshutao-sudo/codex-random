const assert=require('node:assert/strict'), e=require('../engine.js'), specs=require('../chambers.js');
const build=(map,period=3,limit=20)=>e.build({map,period,limit});
const run=(r,moves)=>[...moves].reduce((s,d)=>e.step(r,s,d),e.initial(r));
const corridor=build(['########','#*.....#','#.@$o..#','########'],2,5);
assert.equal(corridor.arrival[10],2);
assert.equal(corridor.arrival[18],4);
assert.equal(corridor.arrival[corridor.docks[0]],Infinity);
assert.equal(run(corridor,'R').status,'won');
const twin=build(['########','#@$$oo*#','########']);
assert.equal(e.step(twin,e.initial(twin),'R').turn,0);
assert.equal(run(twin,'U').turn,0);
const loss=build(['########','#*@$..o#','########'],1);
assert.equal(run(loss,'R').status,'active'); // Keeper escaped its old tile.
const exposedKeeper=build(['#######','#*....#','#.@$o.#','#######'],1);
assert.equal(run(exposedKeeper,'U').status,'keeper-lost');
const sample=build(['########','#*$...o#','#...@..#','########'],1);
assert.equal(run(sample,'L').status,'amber-lost');
const budget=build(['########','#@.$.o*#','########'],5,1);
assert.equal(run(budget,'R').status,'timeout');
assert.equal(run(build(['######','#@$o*#','######'],1,1),'R').status,'won');
for (const spec of specs) {
  const room=e.build(spec);
  let wave=new Set(room.tiles.flatMap((t,i)=>t==='*'?[i]:[]));
  for(let turn=1;turn<=spec.limit;turn++) {
    if(turn%spec.period===0) {
      const expanded=new Set(wave);
      for(const i of wave)for(const d in e.directions) {
        const n=e.neighbor(room,i,d);
        if(n>=0&&!['o','#'].includes(room.tiles[n]))expanded.add(n);
      }
      wave=expanded;
    }
    assert.deepEqual(wave,new Set(room.arrival.flatMap((t,i)=>t<=turn?[i]:[])));
  }
}
console.log('PASS: blocked move, double-push, simultaneous propagation, seal insulation, keeper/sample loss, timeout, last-step win; every chamber matched explicit wave simulation.');
