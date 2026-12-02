import assert from 'node:assert/strict';
import {defaults,sheet,exportSVG,bounds} from '../sheet.mjs';

const cases=[defaults,{width:275,depth:21,height:60,thickness:2.6,kerf:.18,fingers:15},{width:5,depth:2000,height:5,thickness:.3,kerf:0,fingers:51}];
for(const params of cases){
  const s=sheet(params),svg=exportSVG(s);
  const boxes=s.panels.map(p=>bounds(p.cut.map(([x,y])=>[x+p.dx,y+p.dy])));
  for(const [i,a] of boxes.entries()){
    assert.ok(a.left>=4.999 && a.top>=4.999 && a.right<=s.width-4.999 && a.bottom<=s.height-4.999);
    for(const b of boxes.slice(i+1))assert.ok(a.right+7.999<=b.left || b.right+7.999<=a.left || a.bottom+7.999<=b.top || b.bottom+7.999<=a.top);
  }
  assert.equal((svg.match(/<path /g)||[]).length,6);
  assert.equal((svg.match(/ Z"/g)||[]).length,6);
  assert.equal(svg.includes('<text'),false);
}
for(const patch of [{kerf:-.01},{kerf:3},{thickness:0},{height:NaN},{fingers:8},{depth:2001},{width:5,thickness:3,kerf:2,fingers:51}])
  assert.throws(()=>sheet({...defaults,...patch}));
console.log('3 layouts, 18 contained panels, 45 clearance pairs, 7 invalid inputs, 18 closed unlabelled paths passed.');
