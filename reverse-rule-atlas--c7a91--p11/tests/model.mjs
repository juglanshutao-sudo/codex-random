import assert from 'node:assert/strict';
import {newAtlas,createFork,readAtlas,checkpoint,createPlate} from '../src/model.mjs';
import {proof,printSVG} from '../src/proof.mjs';
import {travel,flip} from '../src/engine.mjs';
const state=newAtlas();state.probe=-13;state.cell=4;
const original=structuredClone(state.plates[0]);createFork(state);
assert.deepEqual(state.plates[0],original);
const p=state.plates[1];
assert.deepEqual(p.reference,checkpoint(original,-13));
assert.equal(p.pair[0],p.reference.pair[0]);assert.equal(p.pair[1],flip(p.reference.pair[1],4));
const diff=proof(state);assert.equal(diff.pixels[state.radius].filter(Boolean).length,1);assert.ok(diff.changed>1);
assert.ok(diff.pixels[state.radius-1].every(x=>x===0));
state.view='source';const ref=proof(state);state.plates[0].rule=0;assert.deepEqual(proof(state).pixels,ref.pixels);
const reopened=readAtlas(JSON.parse(JSON.stringify(state)));assert.deepEqual(reopened,state);assert.equal(printSVG(state),printSVG(reopened));
const end=checkpoint(p,97);
const recovered=readAtlas({version:1,format:'reverse-rule-pair',...end}).plates[0];
assert.deepEqual(travel(recovered.pair,recovered.rule,p.anchor-97),p.pair);
for(const width of [1,2,31,51,79,95,127])for(let s=0;s<3;s++) {
  const pl=createPlate(s,width);assert.equal(pl.pair[1].length,width);
  assert.deepEqual(travel(travel(pl.pair,pl.rule,17),pl.rule,-17),pl.pair);
}
for(const modify of [s=>s.version=2,s=>s.probe='2',s=>s.plates[1].pair[1]='2',s=>s.plates[1].source.plate=1,s=>s.palette='constructor',s=>s.plates[1].anchor=10000,s=>s.plates[1].reference.pair[0]='0',s=>s.plates[1].name=null,s=>s.active=-1]){
  const bad=structuredClone(state);modify(bad);assert.throws(()=>readAtlas(bad));
}
assert.throws(()=>readAtlas({version:1,format:'reverse-rule-pair',...end,pair:['0','11']}));
console.log('PASS: negative-time fork, one flipped cell, adjacent unchanged row, frozen source, round-trip serialization, SVG identity, cold recovery, 21 preset-width cases and 10 invalid files.');
