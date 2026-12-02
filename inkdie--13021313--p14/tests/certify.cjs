const assert=require('node:assert/strict'), G=require('../engine'), levels=require('../levels');
const certificates={};
for(const l of levels){
  const proof=G.solve(l);assert.ok(proof,l.name+' requires a solution within budget');
  assert.equal(G.walk(l,proof.path).printed,l.goals.length);assert.equal(G.solve(l,proof.length-1),null);
  certificates[l.id]=proof;
}
console.log(JSON.stringify(certificates,null,2));
