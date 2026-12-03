"use strict";
const {test}=require("node:test"), assert=require("node:assert/strict");
const fs=require("node:fs");
const {parseGerber,inspect,clearance,DEFAULTS}=require("../geometry");
const file=name=>fs.readFileSync("examples/"+name,"utf8");
const prefix="%FSLAX46Y46*%\n%MOMM*%\n%ADD10C,0.4*%\nD10*\n";
const make=body=>parseGerber(prefix+body+"\nM02*\n");
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,a+" vs "+b);
test("实际 KiCad 9 导出可重现三档数量与源行",()=>{
  const src=file("coupon-F_Paste.gbr"),r=inspect(parseGerber(src));
  assert.equal(r.layer,"Paste,Top");assert.equal(r.flashes.length,57);
  assert.deepEqual(r.scenarios.map(s=>s.count),[8,23,23]);assert.equal(r.pairs.length,6);
  for(const f of r.flashes) assert.match(src.split("\n")[f.line-1],/D03\*$/);
  assert.deepEqual([...new Set(r.flashes.map(p=>p.component))],["U1","U2","J1","R1"]);
});
test("英寸及毫米、前后省零、模态单轴与负数一致",()=>{
  const mm=parseGerber(file("equivalent-mm.gbr")).flashes;
  const inch=parseGerber(file("equivalent-inch.gbr")).flashes;
  assert.deepEqual(mm.map(f=>[f.x,f.y]),[[25.4,-12.7],[26.67,-12.7],[26.67,-10.16]]);
  for(let i=0;i<3;i++)for(const key of ["x","y","w","h","r","area","perimeter"])close(mm[i][key],inch[i][key]);
});
test("圆直径 0.4：面积比 1 / 0.5，等于门槛通过",()=>{
  const rep=inspect(make("X0Y0D03*"),{thicknesses:[.1,.2],area:1,aspect:4,web:0});
  close(rep.scenarios[0].rows[0].ar,1); close(rep.scenarios[1].rows[0].ar,.5);
  assert.deepEqual(rep.scenarios.map(s=>s.count),[0,1]);
});
test("核矩形解算与独立解析值相符，外框相交的对角圆仍有桥宽",()=>{
  const circle={shape:"C",w:1,h:1,r:.5,x:0,y:0};
  close(clearance(circle,{...circle,x:.8,y:.8}),Math.SQRT2*.8-1);
  const capsule={w:1,h:.4,r:.2,x:0,y:0}, rect={w:.4,h:.4,r:0,x:1,y:.5};
  close(clearance(capsule,rect),Math.hypot(.5,.3)-.2);
  const f=parseGerber(file("equivalent-mm.gbr")).flashes[2];
  close(f.area,(.762-.254)*.254+Math.PI*(.254/2)**2);
  close(f.perimeter,2*(.762-.254)+Math.PI*.254);
});
test("真实间隙压线通过；接触或重复不输出孤立单孔释放比",()=>{
  const layer=make("X0Y0D03*\nX520000D03*");
  const good=inspect(layer,{...DEFAULTS,web:.12});
  assert.equal(good.pairs.length,0);
  const bad=inspect(layer,{...DEFAULTS,web:.12001});close(bad.pairs[0].gap,.12);
  for(const coord of ["400000","0"]){
    const r=inspect(make("X0Y0D03*\nX"+coord+"D03*"),{...DEFAULTS,web:0});
    assert.equal(r.pairs[0].kind,"contact"); assert.equal(r.scenarios[0].rows[0].ar,null);
  }
});
test("移位不增加开口，首次省略坐标明确报错",()=>{
  assert.deepEqual(make("X3000000Y1000000D02*\nY2500000D03*").flashes.map(p=>[p.x,p.y]),[[3,2.5]]);
  assert.throws(()=>make("X0D03*"),/首次定位/);
});
test("绘线、区域、内孔、clear、区域重复、宏、负片及错层等全层拒绝",()=>{
  for(const c of ["X1Y0D01*","G36*","%ADD11C,1X0.1*%","%LPC*%","%SRX2Y2I1J1*%","%LR45*%","%ADD11P,1X6*%","%TF.FileFunction,Copper,L1,Top*%","G04 #@! TF.FilePolarity,Negative*","%IPNEG*%","%MIAX1BY0*%"]) assert.throws(()=>make("X0Y0D03*\n"+c),/第 6 行/);
  assert.throws(()=>parseGerber(file("unsupported-macro.gbr")),/第 3 行/);
});
test("不完整声明、范围、文件尾和参数故障均有诊断",()=>{
  for(const src of [prefix+"X0Y0D03*",prefix+"M02*",prefix+"X0Y0D03*M02*X0D03*",prefix+"%FOO",prefix+"D11*X0Y0D03*M02*",prefix+"X99999999999Y0D03*M02*"]) assert.throws(()=>parseGerber(src));
  for(const opt of [{thicknesses:[0]}, {thicknesses:[.1,.1]}, {area:NaN}, {web:-1}])assert.throws(()=>inspect(make("X0Y0D03*"),{...DEFAULTS,...opt}));
});
test("直径 0.4 mm 圆孔反算并保留双判据和并列开口",()=>{
  const r=inspect(make("X0Y0D03*\nX1000000D03*"),{thicknesses:[.099,.1,.101], area:1,aspect:4,web:0});
  assert.equal(r.releaseLimit.state,"bounded");
  close(r.releaseLimit.maxMm,.1);
  assert.deepEqual(r.releaseLimit.limiting.map(f=>[f.n,f.line,f.criteria]),[[1,5,["area","aspect"]],[2,6,["area","aspect"]]]);
  assert.deepEqual(r.scenarios.map(s=>s.releaseFailures),[0,0,2]);
  assert.equal(r.releaseLimit.thickestCandidateMm,.1);
});
test("薄桥限制独立于反算，关闭门槛和接触不产生虚假厚度",()=>{
  const base={thicknesses:[.1,.2],area:0,aspect:0,web:.12};
  const free=inspect(make("X0Y0D03*\nX500000D03*"),base);
  assert.equal(free.releaseLimit.state,"unbounded");
  assert.equal(free.releaseLimit.maxMm,null);
  assert.deepEqual(free.releaseLimit.limiting,[]);
  assert.equal(free.releaseLimit.thickestCandidateMm,.2);
  assert.equal(free.pairs.length,1);
  const merged=inspect(make("X0Y0D03*\nX100000D03*\nX1000000D03*"),{...base,area:1});
  assert.equal(merged.releaseLimit.state,"indeterminate");
  assert.equal(merged.releaseLimit.maxMm,null);
  assert.equal(merged.releaseLimit.thickestCandidateMm,null);
  assert.deepEqual(merged.releaseLimit.contactIds,[1,2]);
  assert.equal(merged.releaseLimit.byFlash[2].n,3);
  close(merged.releaseLimit.byFlash[2].maxMm,.1);
});
