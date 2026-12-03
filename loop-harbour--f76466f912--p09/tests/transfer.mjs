import assert from 'node:assert/strict';
import {fresh,frames,initial,studies,solved} from '../game.mjs';
import {allMoves,signature} from '../rules.mjs';
import {importGame,exportGame,routeLegs,maxBytes} from '../transfer.mjs';
for(const mode of ['local','cpu','study']){
 const g=fresh(mode,mode==='study'?2:0), legal=allMoves(initial(mode,g.level),1);
 const m=mode==='study'?legal.find(m=>solved(g.level,m)):legal[0];g.history.push(signature(m));
 const result=importGame(exportGame(g));assert.deepEqual(result,g);assert.deepEqual(frames(g),frames(result));
}
const item=JSON.parse(exportGame(fresh()));
for(const mutate of [x=>x.version=9,x=>x.rules='unknown',x=>x.origin[0]=0,x=>x.game.history=['broken'],x=>x.game.agreed=true,x=>{x.game.mode='cpu';x.game.level=2;}]){
 const bad=structuredClone(item);mutate(bad);assert.throws(()=>importGame(JSON.stringify(bad)));
}
assert.throws(()=>importGame(' '.repeat(maxBytes+1)));assert.throws(()=>importGame('{'));
let tested=0;
studies.forEach((p,i)=>{
 for(const m of allMoves(initial('study',i),1).filter(m=>m.arcs)){
   const legs=routeLegs(m);
   assert.deepEqual(legs.flatMap(l=>l.move.edges),m.edges);
   assert.deepEqual([m.from,...legs.flatMap(l=>l.move.path.slice(1))],m.path);
   assert.equal(legs.filter(l=>l.arc).length,m.arcs);
   for(const l of legs)if(l.arc)assert.equal(l.end-l.start,1);
   tested++;
 }
});
console.log('Three game modes round-trip; eight invalid transfers rejected;',tested,'routes reconstructed exactly from straight legs and arcs.');
