const assert=require('node:assert/strict'),G=require('../core.js');
const original=G.create('北|sea|月|rise','marks');
original.rows.forEach((r,i)=>r.body=['初雪向','from the','灯照','we all'][i]);
original.rows[2].before=true;
function plan(source,mode){return G.revise(original,G.create(source,'marks'),mode);}
const inserted=plan('sea|北|sea|月|rise');
assert.deepEqual(inserted.draft.rows.map(r=>r.body),['','初雪向','from the','灯照','we all']);
assert.equal(inserted.draft.rows[3].before,true);
assert.deepEqual(plan('北|月|rise').unused,[{line:2,anchor:'sea',body:'from the'}]);
assert.deepEqual(plan('sea|北|sea|月|rise','lines').draft.rows.map(r=>r.body),['初雪向','from the','灯照','we all','']);
assert.equal(plan('月').draft.rows[0].before,false);
const repeated=G.create('sea sea rise');repeated.rows.forEach((r,i)=>r.body=String(i));
assert.deepEqual(G.revise(repeated,G.create('sea rise')).draft.rows.map(r=>r.body),['0','2']);
assert.equal(G.readings(original).terminal,'北sea月rise');
console.log('Matched inserted, removed and repeated anchors; retained stanza, first-row bound, positional fallback and original draft.');
