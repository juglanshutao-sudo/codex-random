'use strict';
const assert=require('node:assert/strict');
const {performance}=require('node:perf_hooks');
const {DEFAULT,R,geometry,recipe}=require('../engine.js');
const {render}=require('../plate.js');
const summary={},timings=[];
for(const field of ['drift','halo','split']){
 let weighted=0,tested=0,smallest=Infinity;
 for(let i=0;i<60;i++){
  const config={...DEFAULT,seed:'case '+i,field,density:100,figures:7};
  const start=performance.now(),g=geometry(config);
  timings.push(performance.now()-start);
  assert.equal(g.stars.length,1040);
  assert.equal(new Set(g.groups.map(x=>x.name)).size,7);
  assert.ok(g.groups.every(x=>x.ids.length>=4));
  const sparse=geometry({...config,density:0,figures:0});
  assert.deepEqual(sparse.stars,g.stars.slice(0,240));
  assert.equal(sparse.groups.length,0);
  const grouped=new Set(g.groups.flatMap(x=>x.ids));
  for(let j=0;j<g.stars.length;j++){
   const p=g.stars[j];
   assert(p.x>=R.x && p.x<=R.x+R.w && p.y>=R.y && p.y<=R.y+R.h);
   for(let k=0;k<j;k++){
    const b=g.stars[k],dx=p.x-b.x,dy=p.y-b.y;
    smallest=Math.min(smallest,dx*dx+dy*dy);
   }
   if(grouped.has(j))continue;
   const u=(p.x-R.x)/R.w,v=(p.y-R.y)/R.h;
   // Independent, deliberately coarse summaries omit the generator's seeded waviness.
   let on=false;
   if(field==='drift')on=Math.abs(v-(.76-.53*u))<.2;
   if(field==='halo')on=Math.abs(Math.hypot((u-.52)*1.45,v-.5)-.36)<.15;
   if(field==='split')on=Math.min(Math.abs(u-.29),Math.abs(u-.74))<.15;
   weighted+=Number(on);tested++;
  }
 }
 assert(Math.sqrt(smallest)>=5.4);
 assert(weighted/tested>.57);
 summary[field]={seeds:60,minPairDistance:Number(Math.sqrt(smallest).toFixed(4)),fractionInBroadPattern:Number((weighted/tested).toFixed(3))};
}
const special=['Gloam <&> " \u{1f311}','漢'.repeat(48),'x'.repeat(48),'a/b'];
for(const seed of special){
 const p={...DEFAULT,seed},g=geometry(p);
 assert.equal(render(g),render(geometry(JSON.parse(JSON.stringify(p)))));
 assert.notEqual(render(g),render(geometry({...p,ink:'ember'})));
 assert.deepEqual(g.stars,geometry({...p,ink:'ember',figures:0}).stars);
}
for(const invalid of [{version:2},{seed:' '},{seed:'a'.repeat(49)},{seed:'bad\u0000'},{seed:'bad\ud800'},{field:'random'},{ink:'__proto__'},{density:-1},{density:10.5},{figures:8}]){
 assert.throws(()=>recipe({...DEFAULT,...invalid}));
}
console.log(JSON.stringify(summary,null,2));
console.log('180 full fields; independent all-pairs check; 4 Unicode/punctuation/boundary seeds; 10 invalid edits rejected.');
console.log('Local geometry p95',timings.sort((a,b)=>a-b)[Math.floor(.95*timings.length)].toFixed(1),'ms');
