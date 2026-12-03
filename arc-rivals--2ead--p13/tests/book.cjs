const assert=require('node:assert/strict');
const book=require('../book.js');
const first={opening:'gift',mode:'local',human:0,round:1,previous:null,prefix:[[1,3]],history:[[1,3],[2,8],[4,6],[5,7]]};
const normal=book.read(first);
const other={...first,opening:'branch',history:[[1,3],[4,5]]};
book.add(normal,other,0,1);
assert.deepEqual(book.read(JSON.parse(JSON.stringify(normal))),normal);
const broken=[
  b=>b.lines[1].parent=1, b=>b.lines[1].depth=2, b=>b.active=3,
  b=>b.lines[1].state.history.push([3,8]), b=>b.lines[0].depth=1,
  b=>b.lines[0].state.prefix=[[2,3]], b=>b.version=99,
];
for(const breakBook of broken){
  const data=structuredClone(normal);breakBook(data);
  assert.throws(()=>book.read(data));
}
console.log(JSON.stringify({legacyRead:true,validBranchRoundTrip:true,rejected:broken.length}));
