const assert=require("node:assert/strict");
const fs=require("node:fs");
const {ticks,frac,compile,mirror}=require("../engine.js");
const phrases=require("../repertoire.js");
const base={...phrases[0],events:[],bars:1};
const S=(id,lane,at,dur,dir="F",kind="move")=>({id,lane,at,dur,dir,kind});
const checks=[];
function check(label,fn){fn();checks.push(label);}
check("三份原创谱和独立 JSON 一致，每份四小节无冲突，终点双承重",()=>{
  phrases.forEach((s,i)=>{
    assert.deepEqual(s,JSON.parse(fs.readFileSync(__dirname+"/../examples/phrase-"+(i+1)+".json")));
    const c=compile(s);
    assert.deepEqual(c.issues,[]);assert.equal(s.bars,4);assert.equal(c.at(c.end).support,"both");
    assert.deepEqual(mirror(mirror(s)),s);
    assert.equal(new Set(c.rows.map(r=>r.t)).size,c.rows.length);
    assert(c.rows.every((r,i)=>i===0||r.t>c.rows[i-1].t));
  });
});
check("整体镜像后，所有半拍上的接触和坐标水平对称",()=>{
 for(const s of phrases){
   const a=compile(s),b=compile(mirror(s));
   for(let t=0;t<=a.end;t+=48){const x=a.at(t),y=b.at(t);for(const [u,v] of [["L","R"],["R","L"]]){
     assert.equal(x.contact[u],y.contact[v]);assert(Math.abs(x.pos[u][0]+y.pos[v][0])<1e-12);assert.equal(x.pos[u][1],y.pos[v][1]);
   }}
 }
});
check("三连音区段的起点、中点、终点均有精确整数键",()=>{
  const c=compile({...base,events:[S("a","LS","1/3","1/3")]});
  assert.equal(frac(32),"1/3");assert.equal(frac(48),"1/2");assert.equal(frac(64),"2/3");
  assert.equal(c.at(32).phase,"左脚触地");assert.equal(c.at(48).phase,"左脚承接");assert.equal(c.at(64).phase,"右脚释放");
  assert.deepEqual(c.issues,[]);
});
check("未指定支撑维持至明确步末，姿态不会推断出另一脚承重",()=>{
 const c=compile({...base,initial:"?",events:[S("g","LG",0,1),S("s","LS",2,1)]});
 assert.equal(c.at(0).support,"?");assert.equal(c.at(96).contact.R,"?");assert.equal(c.at(240).support,"?");assert.equal(c.at(288).support,"L");
});
check("同脚载重姿态冲突准确报告符号，移至空腿即可恢复",()=>{
  let c=compile({...base,events:[S("g","RG",0,1)]});
  assert.deepEqual(c.issues.map(x=>[x.ids,x.t]),[[["g"],0]]);
  c=compile({...base,events:[S("g","LG",0,1)]});assert.deepEqual(c.issues,[]);
});
check("同脚区间重叠定位两符号，接边不重叠",()=>{
  let c=compile({...base,events:[S("a","LS",0,2),S("b","LG",1,2)]});
  assert(c.issues.some(x=>x.ids.includes("a")&&x.ids.includes("b")&&x.t===96));
  c=compile({...base,events:[S("a","LG",0,1),S("b","LS",1,2)]});assert.deepEqual(c.issues,[]);
});
check("盒步转录的双承重和收脚位置",()=>{
 const s=JSON.parse(fs.readFileSync(__dirname+"/../examples/box-fragment.json")),c=compile(s),end=c.at(3*96);
 assert.deepEqual(c.issues,[]);assert.equal(end.support,"both");assert.deepEqual(end.contact,{L:true,R:true});
 assert.equal(end.pos.L[1],end.pos.R[1]);assert(Math.abs(end.pos.R[0]-end.pos.L[0]-.16)<1e-12);
});
check("空脚单独持重、部分覆盖持重和双脚同落均有定位",()=>{
 for(const events of [[S("a","LS",0,1,"C","hold")],[S("b","LS",0,2),S("c","RS",1,1,"C","hold")],[S("d","LS",0,1),S("e","RS",0,1)]]){
   assert(compile({...base,events}).issues.length);
 }
});
check("坏时值、越界、重复编号和结构错误均拒绝",()=>{
 for(const value of ["1/7","-1","0/0","abc",".5",Infinity])assert.throws(()=>ticks(value));
 for(const events of [[S("a","LS",0,0)],[S("a","LS",3,2)],[S("x","LG",0,1),S("x","LS",1,1)],[S("i","RG",0,1,"F","hold")],[S("k","LS",[],1)],[S("n","LS",1,1,["L"])]])assert.throws(()=>compile({...base,events}));
 assert.throws(()=>compile({...base,instructions:{},events:[]}));
});
check("步幅只改变示意距离，两拍终点状态不变",()=>{
 const small=compile({...base,stride:.4,events:[S("left","LS",0,2)]}).at(192);
 const big=compile({...base,stride:1.6,events:[S("left","LS",0,2)]}).at(192);
 assert.equal(small.support,big.support);assert.equal(big.pos.L[1]/small.pos.L[1],4);
});
console.log(JSON.stringify({passed:checks.length,checks},null,2));
