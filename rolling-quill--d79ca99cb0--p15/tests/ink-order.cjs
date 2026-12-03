const assert=require('node:assert/strict');
const Q=require('../core.js'),P=require('../press.js');
const [first]=require('../presets.js');
const pens=[{at:[0,2],ink:'#ABCDEF'},{at:[9,20],ink:'#abcdef'},{at:[-6,1],ink:'#123456'}];
const model=Q.compile({...first,pens,inkOrder:['#ff0000','#123456','#123456','#ABCDEF'],registrationMarks:true});
assert.deepEqual(P.passes(model.doc),['#123456','#abcdef']);
const page=Q.layout(model);
assert.deepEqual(P.plateSet(model,page).map(plate=>plate.pens),[[3],[1,2]]);
assert.throws(()=>Q.validate({...first,inkOrder:['green']}));
assert.throws(()=>Q.validate({...first,registrationMarks:'yes'}));
assert.throws(()=>P.content(P.plateSet(model,page),'#000000'));
const single=Q.compile({...first,pens:[pens[0]]}),singlePage=Q.layout(single);
for (const marks of [false,true]){
  const files=P.archiveFiles(single,singlePage,marks);
  assert.equal(files.length,3);
  const m=JSON.parse(files[0].text);
  assert.equal(files[1].text,files[2].text);
  assert.equal(m.viewBox,singlePage.viewBox);
  assert.equal((files[2].text.match(/inkscape:label="Registration"/g)||[]).length,Number(marks));
}
console.log('case-insensitive ink grouping; stale and duplicate inks reconciled; invalid saved options rejected; one-ink archive/optional crosses/board identity passed.');
