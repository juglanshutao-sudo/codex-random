const assert=require('node:assert/strict');
const E=require('../engine.js'), [l]=require('../levels.js');
const open={...l,map:['......','......','......'],stamps:[{x:0,y:1,face:1,dir:1}],goal:{x:3,y:1},gates:[]};
for (let y=0;y<3;y++) for (const dir of [0,2]) {
  const s={x:dir===0?5:0,y,face:0,dir,stamp:0};
  const cross=E.step(open,s,'F').state;
  assert.equal(cross.y,2-y); assert.equal(cross.face,1);
  const back=E.step(open,{...cross,dir:(dir+2)%4},'F').state;
  assert.equal(back.x,s.x); assert.equal(back.y,y); assert.equal(back.face,0);
  let lap=s;
  for(let i=0;i<6;i++) lap=E.step(open,lap,'F').state;
  assert.equal(lap.x,s.x); assert.equal(lap.y,2-y); assert.equal(lap.face,1);
  for(let i=0;i<6;i++) lap=E.step(open,lap,'F').state;
  assert.equal(lap.x,s.x); assert.equal(lap.y,y); assert.equal(lap.face,0);
}
const path=E.solve(l),flat=E.solve(l,E.start(l),false);
assert.equal(path,'FFFF'); assert.equal(flat,null);
console.log('Both seams × three rows: inverse crossings and one/two circuits passed.');
console.log('Tutorial shortest path = '+path+'; untwisted control = '+flat);
