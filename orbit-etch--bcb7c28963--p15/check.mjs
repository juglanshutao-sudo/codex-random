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

const {topology}=await import('./engine.js');
const recipe={...plates[0],density:.74,exposure:.513};
const gray=trace(recipe,130,110);
const layers=Array.from({length:4},(_,i)=>trace(recipe,130,110,i));
assert.equal(layers.reduce((n,l)=>n+l.layerInside,0),gray.inside);
for(let k=0;k<gray.hits.length;k++){
  assert.equal(layers.reduce((n,l)=>n+l.hits[k],0),gray.hits[k]);
}
const cycle={...recipe,weights:[[0,1,0,0],[1,0,0,0],[0,0,1,0],[0,0,0,1]]};
assert.deepEqual(topology(cycle.weights),{reachable:[true,true,false,false],forcedCycle:[0,1]});
const traceCycle=trace(cycle,780,660);
assert.deepEqual(traceCycle.visits,[190476,190476,0,0]);
assert.equal(traceCycle.hits.filter(n=>n>0).length,2);
assert.deepEqual(topology(recipe.weights).forcedCycle,[]);
console.log('Conditional pixel counts sum to the whole plate; A/B forced cycle matches 380952 recorded visits and two inked pixels.');
