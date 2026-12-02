const assert = require('node:assert/strict');
function probe(a,b,c,d){
  const r=a.map((n,i)=>n-c[i]), v=b.map((n,i)=>n-a[i]-d[i]+c[i]);
  const v2=v[0]**2+v[1]**2;
  const phase=v2?Math.min(1,Math.max(0,-(r[0]*v[0]+r[1]*v[1])/v2)):0;
  return [phase,Math.hypot(r[0]+phase*v[0],r[1]+phase*v[1])];
}
for(const [name,a,b,c,d,expected] of [
  ['crossing',[0,0],[4,4],[4,0],[0,4],[.5,0]],
  ['parallel',[0,0],[4,4],[1,0],[5,4],[0,1]],
  ['holding',[0,0],[8,0],[4,2],[4,2],[.5,2]]]){
  const result=probe(a,b,c,d);assert.deepEqual(result,expected); console.log(name,JSON.stringify(result));
}
