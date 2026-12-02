const assert=require('node:assert/strict');
const {initial,start,step,at,validate}=require('../growth.js');
for(const seed of [0,1847,999999]) {
  const recipe={...initial,seed,events:[{at:11,tool:'erase',x:320,y:390},{at:26,tool:'add',x:670,y:310}]};
  const s=start(recipe);
  for(let k=1;k<=86;k++){
    step(s);
    for(const p of s.sources.filter((_,i)=>i%41===0)){
      // Brute force the full historical tree, independent of the incremental owner update.
      let distance=Infinity,owner=-1;
      s.nodes.forEach((n,i)=>{
        const d=(p.x-n.x)**2+(p.y-n.y)**2;
        if(d<distance){distance=d;owner=i;}
      });
      assert.equal(p.best,owner);assert.equal(p.d2,distance);
    }
  }
  s.nodes.forEach((n,i)=>assert(i===0?n.p===-1:n.p>=0 && n.p<i));
  assert.deepEqual(s.nodes,at(JSON.parse(JSON.stringify(recipe)),86).nodes);
}
assert.throws(()=>validate({...initial,form:'__proto__'}));
assert.throws(()=>validate({...initial,events:Array(49).fill({})}));
console.log('3 seeds: nearest-owner oracle, parent ordering, saved replay, invalid inputs passed');
