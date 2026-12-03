import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {startVariation,readVariation,dieOrigin} from '../variations.mjs';
import {replay,fresh} from '../rules.mjs';
const get=name=>JSON.parse(readFileSync(new URL('../examples/'+name+'.json',import.meta.url)));
const src=get('match'),demo=get('variation'),solo=get('last-stone');
const states=replay(src);
for(let ply=0;ply<src.moves.length;ply++) {
 const v=startVariation(src,ply);assert.deepEqual(replay(v.line).at(-1),states[ply]);
 assert.deepEqual(v.source,src);assert.equal(dieOrigin(src,ply,states[ply]).face,src.moves[ply][0]);assert.deepEqual(readVariation(v),v);
}
assert.throws(()=>startVariation(src,src.moves.length));assert.throws(()=>startVariation(src,-1));
assert.deepEqual(readVariation(demo),demo);
const forkState=replay(demo.line).at(-1);assert.equal(forkState.board[17],-5);assert.ok(!forkState.board.includes(-3));
assert.ok(states[6].board.includes(-3));assert.equal(demo.line.pending,6);
let bad=structuredClone(demo);bad.line.pending=2;assert.throws(()=>readVariation(bad),/来源/);
bad=structuredClone(demo);bad.line.moves[5]=[5,22,17];assert.throws(()=>readVariation(bad),/来源/);
bad=structuredClone(demo);bad.line.moves[0]=[1,0,1];assert.throws(()=>readVariation(bad));
bad=structuredClone(demo);bad.line.layout[0].reverse();assert.throws(()=>readVariation(bad));
const opened=fresh();opened.pending=3;
assert.equal(dieOrigin(opened,0,replay(opened)[0]).kind,'pending');
assert.equal(dieOrigin(fresh(),0,states[0]).kind,'new');
assert.equal(dieOrigin(solo,13,replay(solo)[13]).kind,'solo');
assert.equal(dieOrigin(solo,13,states[0]).kind,'new');
assert.equal(dieOrigin(src,3,replay(solo)[13]).kind,'solo');
assert.equal(dieOrigin(src,src.moves.length,states[0]).kind,'new');
console.log('18 legal fork points; terminal and invalid origin/prefix rejected. Recorded, pending, fresh, exhausted and lone-stone die cases passed.');
