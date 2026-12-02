import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {trace,expose} from './engine.js';
const plates = JSON.parse(readFileSync(new URL('./presets.json',import.meta.url)));
const hash = a => createHash('sha256').update(a).digest('hex');
for(const plate of plates){
  const p = {...plate,density:2,exposure:1};
  const result = trace(p,520,440);
  const {pixels,filled} = expose(p,result.hits);
  assert.equal(result.visits.reduce((a,b)=>a+b),result.samples);
  assert.equal(result.inside,result.samples);
  assert(filled > 3500);
  p.weights.forEach((row,i)=>row.forEach((w,j)=>{if(!w)assert.equal(result.edges[i][j],0)}));
  const signature = hash(pixels);
  assert.equal(hash(expose(p,trace(p,520,440).hits).pixels),signature);
  const unconditioned = {...p,weights:p.weights.map(()=>[1,1,1,1])};
  assert.notEqual(hash(expose(p,trace(unconditioned,520,440).hits).pixels),signature);
  console.log(JSON.stringify({plate:p.id,samples:result.samples,filled,visits:result.visits,sha256:signature}));
}
