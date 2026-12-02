const test = require('node:test');
const assert = require('node:assert/strict');
const E = require('../engine.js');
test('twisted seam changes the best final move with the same incoming pair', () => {
  const s = E.start('trial');
  s.anchor = [1,2];
  s.players[0] = {tip:[3,3],score:0,swaps:0,track:Array(5).fill({})};
  s.players[1].track = Array(5).fill({});
  s.rack = [{id:1,left:[3,3],right:[1,2]},{id:2,left:[3,3],right:[2,1]}];
  const a = id => ({id,rev:false,swap:false});
  assert.equal(E.preview(s,a(1)).gain,3);
  assert.equal(E.preview(s,a(2)).gain,9);
  assert.equal(E.choose(s).action.id,2);
});
test('reversal, two swaps and replay validation', () => {
  const s=E.start('braid');
  assert.deepEqual(E.ends({left:[1,2],right:[3,1]},true,true),[[1,3],[2,1]]);
  let p=s;
  const move = swap => ({id:p.rack[0].id,rev:false,swap});
  for (let i=0;i<4;i++) p=E.advance(p,move(i%2===0));
  assert.throws(()=>E.advance(p,move(true)),/Illegal/);
  assert.throws(()=>E.restore({version:1,seed:'s',moves:[{id:99,swap:false,rev:false}]}),/Illegal/);
});
test('twenty seeded duels complete, reproduce scores, and preserve tile conservation', () => {
  for (let i=0;i<20;i++) {
    let s=E.start('trial-'+i);
    for (let j=0;j<12;j++) {
      const result=E.choose(s);
      assert.ok(result.nodes>0);
      s=E.advance(s,result.action);
      assert.equal(new Set(s.taken.map(m=>m.id)).size,j+1);
    }
    assert.deepEqual(s,E.restore(E.record(s)));
    for (const p of s.players) {
      assert.equal(p.track.length,6);
      assert.ok(p.swaps>=0 && p.swaps<=2);
      assert.equal(p.score,p.track.reduce((a,m)=>a+m.gain,0));
      assert.ok(p.track.at(-1).closing);
    }
  }
});
test('search cannot see future packs', () => {
  const s=E.start('hidden-packets');
  assert.deepEqual(E.choose(s),E.choose({...s,deck:[]}));
});
