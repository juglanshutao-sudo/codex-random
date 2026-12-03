'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {validate,simulate,move,boundary}=require('../engine.js');
const {cases}=require('../evidence/v0-qmk.json');
for (const c of Object.values(cases)) assert.deepEqual(simulate(c.session).output,c.output);
const load=JSON.parse(fs.readFileSync(require.resolve('../examples/one-ms-record.json')));
assert.deepEqual(simulate(load.session).output,load.output);
assert.deepEqual(boundary(load.session,load.selected),load.comparison);
assert.deepEqual(load.comparison.map(p=>p.t),[170,171]);
const s=cases.rolling.session;
const bad=[
  {...s,term:0},{...s,term:501},{...s,mode:'x'},{...s,rules:[]},
  {...s,rules:[{keys:['A','B'],action:'Tab'},{keys:['B','C'],action:'Esc'}]},
  {...s,rules:[{keys:['A','B'],action:'Tab'},{keys:['B','A'],action:'Esc'}]},
  {...s,events:[{t:0,key:'A',edge:'up'}]},
  {...s,events:[{t:0,key:'A',edge:'down'},{t:1,key:'A',edge:'down'}]},
  {...s,events:[{t:1,key:'A',edge:'down'},{t:0,key:'A',edge:'up'}]},
];
bad.forEach(v=>assert.throws(()=>validate(v)));
const moved=move(s,2,99);
assert.equal(moved.index,0);
assert.deepEqual(moved.session.events.map(e=>e.key),['C','A','B','A','B','C']);
const zero={...s,events:[{t:0,key:'A',edge:'down'},{t:41,key:'A',edge:'up'}]};
assert.deepEqual(simulate(zero).steps.map(e=>[e.t,e.label]),[[0,'A ↓'],[41,'窗口结算'],[41,'A ↑']]);
assert.strictEqual(boundary(zero,0),null);
console.log('5 fixed oracle cases; saved session, 1 ms boundary, 9 invalid inputs, reordering, t=0, tie order, no boundary: passed');
