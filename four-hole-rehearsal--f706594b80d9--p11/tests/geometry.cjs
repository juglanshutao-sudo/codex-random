const assert=require('node:assert/strict');
const {defaults,make,validate}=require('../model.js');
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8, a+' != '+b);
const example=make(defaults);
assert.deepEqual(example.totals,{run:240,wrap:136,edge:24,bore:48});
assert.equal(example.length,448); assert.equal(example.cut,57);
assert.deepEqual([1,2,3,4].map(i=>example.hole(i,'front')),[14,54,94,134].map(y=>({x:95,y})));
const expected=['front2','front2','back1','back1','back1','front2','back3','back3','front4','front4','front4','back3','core2','core2'];
assert.deepEqual(example.steps.map(s=>s.face+s.hole),expected);
let cases=0;
for(const side of ['left','right']) for(const width of [45,105,190]) for(const height of [60,148,245]) for(const thickness of [1,4,18]) for(const end of [5,14,40]) for(const spine of [5,10,30]){
  const p={width,height,side,thickness,end,spine};
  if(validate(p))continue;
  const book=make(p), pieces=book.steps.flatMap(s=>s.pieces);
  for(let i=1;i<pieces.length;i++) assert.deepEqual(pieces[i-1].to,pieces[i].from);
  assert.deepEqual(pieces[0].from,pieces.at(-1).to);
  near(book.length,2*(height-2*end)+8*spine+4*end+18*thickness);
  for(let n=1;n<=4;n++) near(book.hole(n,'front').x+book.hole(n,'back').x,width);
  for(const plane of ['front','back']) {
    const paths=pieces.filter(s=>s.plane===plane);
    assert.equal(paths.filter(s=>s.group==='run').length,3);
    assert.equal(paths.filter(s=>s.group==='wrap').length,6);
    const lines=paths.map(s=>[JSON.stringify(s.from),JSON.stringify(s.to)].sort().join('|'));
    assert.equal(new Set(lines).size,9);
  }
  cases++;
}
for(const p of [{width:NaN},{end:40,height:60},{thickness:0},{side:'x'}]) assert.throws(()=>make({...defaults,...p}),RangeError);
console.log(JSON.stringify({valid_geometries:cases,covered:['continuous 3D path','one run per adjacent hole pair per face','six outward strokes per face','identical start and finish','face mirrors','invalid sizes rejected'],a6:{pitch_mm:example.pitch,holes_front:[1,2,3,4].map(i=>example.hole(i,'front')),buckets_mm:example.totals,path_mm:example.length,cut_cm:example.cut}},null,2));
