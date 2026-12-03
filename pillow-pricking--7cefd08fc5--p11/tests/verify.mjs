import assert from 'node:assert/strict';
import fs from 'node:fs';
import {compile,move,pricking} from '../lace.mjs';
const sample=JSON.parse(fs.readFileSync(new URL('../examples/sampler.json',import.meta.url)));
for(const [word,answer] of Object.entries({C:'acbd',T:'badc',CT:'cadb',CTC:'cdab'}))assert.equal([...word].reduce(move,[...'abcd']).join(''),answer);
const m=compile(sample);
const hand=[
 ['Indigo','Sage','Copper','Flax'],['Ochre','Copper','Pine','Flax'],
 ['Plum','Slate','Pine','Flax'],['Pine','Flax','Plum','Slate'],
 ['Pine','Ochre','Flax','Copper'],['Pine','Ochre','Indigo','Sage'],
 ['Indigo','Pine','Sage','Ochre'],['Flax','Copper','Sage','Ochre'],
 ['Plum','Slate','Sage','Ochre']
];
assert.deepEqual(m.steps.map(s=>s.after),hand);
for(const [thread,p] of m.paths){
  assert.equal(p.pieces.at(-1).site,10);
  assert(m.live.get(p.out).threads.includes(thread));
  p.pieces.slice(1).forEach((piece,i)=>assert.deepEqual(piece.line[0],p.pieces[i].line.at(-1)));
}
assert.deepEqual([...m.live.values()].flatMap(v=>v.threads).sort(),[...m.paths.keys()].sort());
const svg=pricking(sample);
assert(svg.includes('width="150mm"'));assert(svg.includes('data-calibration-mm="20"'));
for(const pin of m.pins)assert(svg.includes('data-pin="'+pin.id+'" cx="'+pin.x+'" cy="'+pin.y+'"'));
const altered=structuredClone(sample);altered.sites[2].x=45;
const other=compile(altered);
assert.deepEqual(m.steps,other.steps);
assert.notDeepEqual(m.paths.get('Pine').pieces,other.paths.get('Pine').pieces);
assert.notEqual(pricking(altered),svg);
const around=other.paths.get('Pine').pieces.filter(p=>p.site===3).flatMap(p=>p.line);
assert(around.some(([x,y])=>x>45&&y===19));
const bad=(mutate,rx)=>{const p=structuredClone(sample);mutate(p);assert.throws(()=>compile(p),rx);};
bad(p=>p.sites[2].in=['A','D'],/Step 3.*already used/);
bad(p=>p.sites[1].in=['S1.R','S1.R'],/Step 2.*distinct/);
bad(p=>p.sites[0].in=['S3.R','B'],/Step 1/);
bad(p=>p.sites[4].x=NaN,/Step 5/);
bad(p=>Object.assign(p.sites[2],{x:23,y:17}),/Step 3.*clearance/);
console.log('PASS 4 hand move permutations, 9 hand-calculated outlet quartets, 8 continuous thread paths and exits, 13 exact pinholes, independent geometry perturbation, turn and graph diagnostics.');
