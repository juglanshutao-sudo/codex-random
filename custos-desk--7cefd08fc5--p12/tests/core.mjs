import assert from 'node:assert/strict';
import fs from 'node:fs';
import {events,layout,validate,staffStep} from '../core.mjs';
import {engrave} from '../engrave.mjs';
const exercise=JSON.parse(fs.readFileSync(new URL('../examples/morning.json',import.meta.url)));
const sample={...exercise,syllables:[
 {text:'Lu',groups:[['C4','D4']],clef:'',breakBefore:false},
 {text:'men',groups:[['B3']],clef:'',breakBefore:false},
 {text:'no',groups:[['E4','D4']],clef:'F3',breakBefore:true},
 {text:'vum',groups:[['C4']],clef:'',breakBefore:false}
]};
const expected=['C4','D4','B3','E4','D4','C4'];
const known={C2:{C4:2,D4:3,B3:1,E4:4},F3:{E4:3,D4:2,C4:1}};
for(const [c,pitches] of Object.entries(known))for(const [p,s] of Object.entries(pitches))assert.equal(staffStep(p,c),s);
for(const w of [200,340,680]){
 const plan=layout(sample,w);assert.deepEqual(plan.errors,[]);
 for(const [k,l] of plan.lines.entries()){
   const next=plan.lines[k+1];
   if(next){
     const p=sample.syllables[next.cells[0].i].groups[0][0];assert.deepEqual(l.guide,{pitch:p,step:known[l.clef][p]});
   }else assert.equal(l.guide,null);
 }
 assert.deepEqual(events(sample).map(p=>p.pitch),expected);
 assert.deepEqual(events(sample).map(p=>p.midi),[60,62,59,64,62,60]);
 console.log(w,JSON.stringify(plan.lines.map(l=>[l.clef,l.cells.map(c=>c.i),l.guide])));
}
assert.deepEqual(layout(sample,340).lines[0].guide,{pitch:'E4',step:4});
assert.deepEqual(layout({...sample,clef:'C3'},340).lines[0].guide,{pitch:'E4',step:6});
const bad=structuredClone(sample);bad.syllables[0].text='W'.repeat(45);assert.equal(layout(bad,200).errors[0].index,0);
bad.syllables[0].groups=[['A4','A4']];assert.throws(()=>validate(bad));
const hostile=structuredClone(sample);hostile.syllables[0].text='<script>&';
const svg=engrave(hostile,layout(hostile,680));assert.ok(svg.includes('&lt;script&gt;&amp;'));assert.ok(!svg.includes('<script>'));assert.ok(!svg.includes('tabindex'));
console.log('PASS independent C2/F3 pitch fixture, widths, MIDI, unfit groups, validation and escaped export.');
