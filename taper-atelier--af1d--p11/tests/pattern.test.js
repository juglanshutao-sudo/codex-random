"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs"), os=require("node:os"), path=require("node:path");
const exportSet=require("../cli");
const taper=require("../pattern");
const near=(a,b,tolerance=1e-7)=>assert.ok(Math.abs(a-b)<tolerance,`${a} vs ${b}`);
function walk(band,bottom) {
  let last=band.point(bottom,0), sum=0;
  for(let i=1;i<=2000;i++) {
    const next=band.point(bottom,i/2000);
    sum+=Math.hypot(next[0]-last[0],next[1]-last[1]);last=next;
  }
  return sum*band.copies;
}
for(const [ra,rb,h] of [[10,13,4],[13,10,4],[80,80,118],[80,80.000000001,118],[8,88,6]]) {
  test(`reassemble both rims of ${ra} → ${rb} at height ${h}`,()=>{
    const result=taper.develop({version:1,name:"Trial",stations:[[0,ra],[h,rb]],tab:6});
    const b=result.bands[0];
    near(walk(b,false),2*Math.PI*ra,.0001);near(walk(b,true),2*Math.PI*rb,.0001);
    for(const t of [0,.25,.5,.75,1]) {
      const p=b.point(false,t),q=b.point(true,t);
      near(Math.hypot(p[0]-q[0],p[1]-q[1]),Math.hypot(h,rb-ra));
    }
    assert.ok(b.height<=210 && b.w<=184);
    assert.equal((taper.sheet(result,0).match(/class="register"/g)||[]).length,6);
  });
}
test("recovered profile yields byte-identical sheets and adjacent rim lengths",()=>{
  const a=taper.develop(taper.example), b=taper.develop(JSON.parse(JSON.stringify(a.profile)));
  assert.equal(a.copies,3);
  for(let i=0;i<a.bands.length;i++) {
    assert.equal(taper.sheet(a,i),taper.sheet(b,i));
    if(i)near(a.bands[i-1].lower,a.bands[i].upper);
  }
});
test("invalid and oversize jobs identify the user's correction",()=>{
  for(const [stations,re] of [[[[0,2],[0,5]],/station/i],[[[0,-3],[4,5]],/radii/i],[[[0,80],[500,80]],/insert a station/i]])
    assert.throws(()=>taper.develop({...taper.example,stations}),re);
  assert.throws(()=>taper.develop({...taper.example,tab:0}),/overlap/);
});
test("CLI opens a profile, exports finished set, protects an existing output",()=>{
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),"taper-test-")),out=path.join(temp,"set");
  try{
    const run=()=>exportSet([path.join(__dirname,"../examples/lantern.json"),out]);
    run();assert.equal((fs.readFileSync(path.join(out,"print.html"),"utf8").match(/<svg /g)||[]).length,9);
    const expected=taper.develop(JSON.parse(fs.readFileSync(path.join(out,"profile.json"))));
    assert.equal(fs.readFileSync(path.join(out,"band-2.svg"),"utf8"),taper.sheet(expected,1));
    assert.throws(run,/new output/);
  }finally{fs.rmSync(temp,{recursive:true,force:true});}
});
test("common split count keeps a narrow-neck lap within its receiving panel",()=>{
  const profile={version:1,name:"Narrow neck",stations:[[0,2],[25,2],[105,100]],tab:20};
  assert.throws(()=>taper.develop(profile),/Band 1.*3.141593 mm.*4 copies/);
  const fixed=taper.develop({...profile,tab:2});
  assert.ok(fixed.bands.every(b=>b.tab < b.upper && b.tab < b.lower));
});
test("fit-gauge strips reassemble the measured rim, including large planar arcs",()=>{
  for(const p of [taper.example,{version:1,name:"Wide crown",stations:[[0,7],[3,83]],tab:3}]){
    const set=taper.develop(p), gauge=taper.fitGauges(set);
    assert.equal(gauge.copies%set.copies,0);
    for(const {r,length,lap} of gauge.strips){
      near(length*gauge.copies,2*Math.PI*r);
      assert.ok(length+lap<=182 && lap<length);
    }
    assert.match(taper.gaugeSheet(set),/50 × 10 mm/);
  }
});
