import assert from 'node:assert/strict';
import {fresh,validate,layout,area,overlap,split,paint,svgText} from '../geometry.mjs';
function check(label,s){
  assert(validate(s));
  const m=layout(s);
  for(let i=0;i<m.stones.length;i++){
    const a=m.stones[i];
    assert(area(a.poly)>0);
    assert(a.box[0]>=0&&a.box[1]>=0&&a.box[2]<=840&&a.box[3]<=480);
    for(let j=0;j<i;j++)assert(!overlap(a,m.stones[j]),label+' overlap');
  }
  assert.equal((svgText(s,m).match(/<polygon /g)||[]).length,m.stones.length);
  console.log(label,JSON.stringify({stones:m.stones.length,holes:m.holes.length,short:m.short}));
  return m;
}
const s=fresh(),m=check('river',s);assert.equal(m.holes.length,0);
const straight=fresh();straight.points=straight.points.map((p,i)=>[70+i*95,240]);
const line=check('straight',straight);assert.equal(line.holes.length,0);assert.equal(line.stones.length,274);
straight.stagger=false;assert.equal(check('aligned',straight).stones.length,270);
const bend=fresh(2);assert(check('tight return',bend).holes.some(h=>h.reason==='内弯翻折'));
const crossed=fresh();crossed.points=[[100,100],[350,200],[720,355],[700,115],[440,210],[170,345],[290,200],[580,112]];
assert(check('crossing',crossed).holes.some(h=>h.reason==='石片相交'));
const short=fresh();short.points=short.points.map(()=>[200,200]);assert(check('zero length',short).short);
const stone=m.stones[84];
assert(paint(s,stone,5));assert(split(s,stone,m.length));const splitModel=check('split painted piece',s);
assert.equal(splitModel.stones.length,m.stones.length+1);
assert.equal(splitModel.stones.filter(st=>st.row===stone.row&&st.lo>=stone.lo&&st.hi<=stone.hi&&st.color===5).length,2);
assert.equal(svgText(s),svgText(JSON.parse(JSON.stringify(s))));
assert(!validate({...s,points:[]}));assert(!validate({...s,pitch:1e50}));assert(!validate({...s,cuts:[{row:1,at:Infinity}]}));
console.log('state round-trip, invalid drafts and SVG count passed');
