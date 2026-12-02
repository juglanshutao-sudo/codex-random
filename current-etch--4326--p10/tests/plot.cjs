const E=require('../engine.js'), Plot=require('../plot.js'), assert=require('node:assert/strict'),fs=require('node:fs');
const result=[];
for(const s of [E.initial,{...E.initial,spacing:3,field:'gyre',seed:0},{...E.initial,spacing:10,field:'shear',seed:999999}]) {
  const lines=E.generate(s), job=Plot.plan(lines);
  const canonical=p=>{
    const a=JSON.stringify(p),b=JSON.stringify(p.slice().reverse());return a<b?a:b;
  };
  for(const [ink,layer] of job.layers.entries()) {
    const expected=lines.filter(p=>Number(p.warm)===ink).map(p=>canonical(p.points.map(([x,y])=>[x+44,y+62]))).sort();
    const drawn=layer.filter(p=>p.length>2).map(canonical).sort();
    assert.deepEqual(drawn,expected);
    for(const pts of layer)for(const [x,y] of pts)assert(x>=0&&x<=768&&y>=0&&y<=544);
  }
  const hatch=job.layers[1].filter(p=>p.length===2);
  assert.equal(hatch.length,35);
  for(const [a,b] of hatch) {
    assert.equal(a[1],b[1]);
    assert(Math.abs(Math.hypot(a[0]-539,a[1]-138)-57)<1e-8);
  }
  assert(job.after<=job.before);
  assert.deepEqual(Plot.route([]),[]);
  result.push({seed:s.seed,field:s.field,spacing:s.spacing,inkPaths:job.layers.map(x=>x.length),beforeMM:job.before,afterMM:job.after});
}
console.log(JSON.stringify(result,null,2));
