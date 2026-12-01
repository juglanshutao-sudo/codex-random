const assert = require("node:assert/strict");
const {presets,validate,analyze,schedule,paper} = require("../engine.js");
const mini=(rows,cols)=>({name:"手算",rows,cols,pitch:5});
assert.deepEqual(analyze(mini("00","00")).closed,[{id:1,area:1}]);
assert.equal(analyze(mini("01","00")).closed.length,0);
assert.equal(analyze(mini("11","11")).stitches.length,0);
function euler(model) {
  const parent = new Map();
  function root(v) {
    if (!parent.has(v)) parent.set(v,v);
    while (parent.get(v)!==v) v=parent.get(v);
    return v;
  }
  for (const [x,y,u,v] of model.stitches) parent.set(root(x+","+y),root(u+","+v));
  return model.stitches.length-parent.size+new Set([...parent.keys()].map(root)).size;
}
let cases=0;
for (const rows of [2,3,4]) for (const cols of [2,3,4]) {
  for (let bits=0;bits<2**(rows+cols);bits++) {
    const s=bits.toString(2).padStart(rows+cols,"0");
    const m=analyze(mini(s.slice(0,rows),s.slice(rows)));
    assert.equal(m.closed.length,euler(m));
    const parsed=[];
    for (const line of schedule(m).split("\n").filter(l=>/^[HV]\d/.test(l))) {
      const [key,steps]=line.split(" | "), n=Number(key.slice(1));
      for (const token of steps.matchAll(/(\d+)-(\d+)/g)) {
        const a=Number(token[1]), b=Number(token[2]);
        parsed.push(key[0]==="H"?[a,n,b,n]:[n,a,n,b]);
      }
    }
    assert.deepEqual(parsed,m.stitches);
    cases++;
  }
}
for (const bad of [{rows:"10x"},{cols:"0"},{pitch:0},{pitch:2.02},{name:""}])
  assert.throws(()=>validate({...presets[0],...bad}));
const m=analyze(presets[0]);
assert.match(paper(m),/width="210mm" height="297mm"/);
assert.match(paper(m),/h50/);
console.log(`3 个手算边界通过；${cases} 组针谱独立回读、平面图欧拉特征对照通过；输入与 A4 单位检查通过。`);
