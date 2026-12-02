import assert from 'node:assert/strict';
import {readAtlas, createFork, checkpoint, endpointSubject, portablePair} from '../src/model.mjs';
import {printSVG} from '../src/proof.mjs';
const sourceFile={format:'reverse-rule-pair',version:1,anchor:0,rule:90,pair:['0101011','1010010']};
const atlas=readAtlas(sourceFile);
atlas.probe=-6;atlas.cell=3;
createFork(atlas);
const branch=atlas.plates[atlas.active];
branch.rule=30;
assert.deepEqual(branch.reference.pair,['0101101','1011000']);
assert.deepEqual(branch.pair,['0101101','1010000']);
const results=[];
for(const view of ['source','plate','difference']){
  atlas.view=view;
  const subject=endpointSubject(atlas);
  for(const t of [-6,0,13]){
    atlas.time=t;
    const end=portablePair(subject,t);
    const expected=checkpoint(view==='source'?branch.reference:branch,t);
    assert.deepEqual(readAtlas(end).plates[0].pair,expected.pair);
    assert.equal(end.rule,view==='source'?90:30);
    results.push({view,t,rule:end.rule,pair:end.pair});
  }
  assert.match(printSVG(atlas),view==='source'?/RULE 90/:/RULE 30/);
}
atlas.view='source';atlas.probe=13;
const before=portablePair(endpointSubject(atlas),13);createFork(atlas);
assert.deepEqual(atlas.plates.at(-1).reference.pair,before.pair);
assert.equal(atlas.plates.at(-1).reference.rule,90);
assert.equal(atlas.plates.at(-1).source.plate,0);
console.log(JSON.stringify(results,null,2));
