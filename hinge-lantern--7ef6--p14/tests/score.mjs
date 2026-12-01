import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parseScore,serialize} from '../score.mjs';
import {solids,defaultTree,path,validTree,overlaps} from '../geometry.mjs';
const original=fs.readFileSync(new URL('../examples/amber-to-oblique.json',import.meta.url),'utf8');
const score=parseScore(original);
assert.deepEqual(parseScore(serialize(score.current,score.cues)),score);
for(const raw of ['null','{}','[','a'.repeat(65537)])assert.throws(()=>parseScore(raw));
for(const update of [{tree:[]},{tree:Array(5).fill('0-2')},{tree:['0-2','0-3','2-3','1-4','1-5']},{solid:'constructor'},{pitch:100},{yaw:-181},{opening:-.001}])
  assert.throws(()=>parseScore(JSON.stringify({...score,current:{...score.current,...update}})));
assert.throws(()=>parseScore(JSON.stringify({...score,cues:Array(17).fill(score.current)})));
const sample=score.cues.at(-1);assert.equal(overlaps(solids.oblique,sample.tree).length,3);
let exchanges=0;
for(const mesh of Object.values(solids))for(const e of mesh.edges.filter(e=>!defaultTree.includes(e.id))){
  for(const cut of path(mesh,defaultTree,e.a,e.b)){
    assert.ok(validTree(mesh,[...defaultTree.filter(id=>id!==cut),e.id]));exchanges++;
  }
}
assert.ok(exchanges>30);
console.log(JSON.stringify({defaultTreeValidExchanges:exchanges,scoreRoundTrip:true,invalidScoreRejections:12,sampleEndpointOverlaps:3}));
