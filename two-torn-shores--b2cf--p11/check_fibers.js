// Isolate each input using a fixed core seam so a changed root cannot explain the output.
const assert=require('node:assert/strict');
const {threadRows,seam,samples,height,validate}=require('./tear.js');
const cut=seam(samples.bend,2417);
const first=threadRows(cut,samples.bend,2417);
assert.deepEqual(first,threadRows(cut,samples.bend,2417));
const hand=threadRows(cut,samples.line,2417);
const seed=threadRows(cut,samples.bend,318);
const degrees=first.map(f=>Math.atan2(f.dy,f.dx)*180/Math.PI);
const lengths=first.map(f=>Math.hypot(f.dx,f.dy));
function changes(rows){
  return rows.filter((f,i)=>Math.abs(first[i].dy-f.dy)>.1 || Math.abs(first[i].dx-f.dx)>.1).length;
}
const counts={
  rows:height-1,handChangesWithCutFixed:changes(hand),seedChangesWithCutFixed:changes(seed),
  angleDegrees:[Math.min(...degrees),Math.max(...degrees)],
  lengthPixels:[Math.min(...lengths),Math.max(...lengths)]
};
assert.ok(counts.handChangesWithCutFixed>150 && counts.seedChangesWithCutFixed>150);
assert.ok(counts.angleDegrees[0]<-10 && counts.angleDegrees[1]>10);
assert.throws(()=>validate({format:'two-shores/1',scene:'home',gap:0,anchors:[],seed:1,finish:'unknown'}));
console.log(JSON.stringify(counts,null,2));
