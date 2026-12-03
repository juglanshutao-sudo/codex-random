import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {layout,events} from '../core.mjs';
import {fromGabc,toGabc} from '../gabc.mjs';
const out=process.argv[2];
if(!out)throw Error('Supply an output directory.');
fs.mkdirSync(out,{recursive:true});
const source=fs.readFileSync(new URL('../examples/two-clefs.gabc',import.meta.url),'utf8');
const score=fromGabc(source);
assert.deepEqual(events(score).map(e=>e.midi),[60,62,59,64,62,60]);
assert.deepEqual(score.syllables.map(s=>s.text),['Lu-','men','no-','vum']);
const generated=toGabc(score,layout(score,500));
assert.match(generated,/men\(eh\+z-f3\) no\(gf\)/);
assert.deepEqual(fromGabc(generated),score);
fs.writeFileSync(path.join(out,'two-clefs.gabc'),generated);
const example=JSON.parse(fs.readFileSync(new URL('../examples/morning.json',import.meta.url),'utf8'));
const summaries=[];
for(const width of [300,440,680]){
  const plan=layout(example,width), text=toGabc(example,plan), copy=fromGabc(text);
  assert.deepEqual(events(copy),events(example));
  assert.deepEqual(copy.syllables.map(s=>s.text),example.syllables.map(s=>s.text));
  assert.deepEqual(copy.syllables.flatMap((s,i)=>s.breakBefore?[i]:[]),plan.lines.slice(1).map(l=>l.cells[0].i));
  assert.deepEqual(copy.syllables.map(s=>s.groups),example.syllables.map(s=>s.groups));
  fs.writeFileSync(path.join(out,'morning-'+width+'.gabc'),text);
  summaries.push({width,lines:plan.lines.length,notes:events(copy).length});
}
function one(notes){return 'name: Test;\n%%\n(c2) a('+notes+') (::)';}
assert.throws(()=>fromGabc(one('fv')),/Unsupported GABC/);
assert.throws(()=>fromGabc(one('abc')),/Unsupported GABC/);
assert.throws(()=>fromGabc(one('am')),/splits pairs/);
assert.throws(()=>fromGabc(generated.replace('eh+z-', 'ej+z-')),/custos disagrees/);
assert.throws(()=>fromGabc(source.replace('%%','mode: 1;\n%%')),/Other headers/);
for(const [where,value,match] of [['text','(markup)',/punctuation/],['groups',[['B5']],/outside GABC/],['groups',[['C4','B4']],/splits pairs/]]){
 const bad=structuredClone(score);bad.syllables[0][where]=value;
 assert.throws(()=>toGabc(bad,layout(bad,680)),match);
}
console.log(JSON.stringify({handwritten:[60,62,59,64,62,60],reflow:summaries,negativeCases:8},null,2));
