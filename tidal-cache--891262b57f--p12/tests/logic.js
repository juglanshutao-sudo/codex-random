const assert=require("node:assert/strict");
const E=require("../engine.js"), boards=require("../boards.js");
let cases=0, observations=0, pathChecks=0;
function oracle(chart,tide) {
  const m=Array.from({length:36},(_,i)=>Array.from({length:36},(_,j)=>{
    if (chart.heights[i]<tide || chart.heights[j]<tide) return Infinity;
    const d=Math.abs(i%6-j%6)+Math.abs(Math.floor(i/6)-Math.floor(j/6));
    return d<=1 ? d : Infinity;
  }));
  for (let k=0;k<36;k++) for (let i=0;i<36;i++) for (let j=0;j<36;j++) m[i][j]=Math.min(m[i][j],m[i][k]+m[k][j]);
  return m;
}
function optimum(rows,ids,qs) {
  if (ids.length<=1) return 0;
  let best=99;
  for(const q of qs) {
    const groups=new Map();
    for(const i of ids) {
      const key=rows[q][i];
      if(!groups.has(key)) groups.set(key,[]);
      groups.get(key).push(i);
    }
    if(groups.size>1) best=Math.min(best,1+Math.max(...Array.from(groups.values(),g=>optimum(rows,g,qs))));
  }
  return best;
}
for (let l=0;l<3;l++) for(let seed=0;seed<8;seed++) {
  const c=E.makeCase(boards,l,seed); cases++;
  const qs=Array.from({length:9},(_,q)=>q);
  for(let t=0;t<3;t++) {
    const oracleMatrix=oracle(c,t);
    for(let d=0;d<3;d++) for(let i=0;i<36;i++) {
      const q=3*d+t, steps=oracleMatrix[c.docks[d]][i], report=Number.isFinite(steps)?Math.ceil(steps/2):-1;
      assert.equal(c.rows[q][i],report); observations++;
      const path=E.route(c,q,i);
      if (Number.isFinite(steps)){
        assert.equal(path[0],c.docks[d]);assert.equal(path.at(-1),i);assert.equal(path.length,steps+1);
        assert.ok(path.every((p,k)=>c.heights[p]>=t && (!k || E.neighbors(p).includes(path[k-1]))));pathChecks++;
      } else assert.deepEqual(path,[]);
    }
    assert.ok(optimum(c.rows,c.candidates,qs.filter(q=>q%3===t))>c.budget);
  }
  assert.equal(optimum(c.rows,c.candidates,qs),c.budget);
  for (const target of c.candidates) {
    const hypothetical={...c,target};
    assert.deepEqual(E.remain(hypothetical,qs),[target]);
  }
  assert.deepEqual(c,E.makeCase(boards,l,seed));
}
const c=E.makeCase(boards,0,24),s=E.fresh(c);
for(const invalid of [-1,9,"0",NaN])assert.equal(E.ask(c,s,invalid),false);
assert.equal(E.ask(c,s,0),true);assert.equal(E.ask(c,s,0),false);assert.equal(E.ask(c,s,1),true);
assert.equal(E.ask(c,s,3),false);assert.deepEqual(E.remain(c,s.queries),[17]);
assert.equal(E.dig(c,s,c.docks[0]),false);assert.ok(E.dig(c,s,17));assert.equal(E.outcome(c,s),"定位成功");
assert.equal(E.dig(c,s,17),false);assert.deepEqual(E.restore(boards,JSON.parse(JSON.stringify(s))).state,s);
for(const overrides of [{v:9},{level:-1},{seed:1000000},{queries:[0,0]},{queries:[0,1,2]},{marks:[3,3]},{selected:36},{dug:c.docks[1]},{aid:0}])
  assert.throws(()=>E.restore(boards,{...s,...overrides}));
for(const [t,verdict] of [[c.target,"命中但证据不足"],[c.candidates.find(x=>x!==c.target),"错址"]]){
 const a=E.fresh(c);E.dig(c,a,t);assert.equal(E.outcome(c,a),verdict);assert.equal(E.ask(c,a,0),false);
}
console.log(JSON.stringify({orientedCharts:cases,oracleObservations:observations,reachableRoutes:pathChecks,allCandidateLeaves:"unique",singleTideWithinBudget:false,sessionBoundaries:"passed"}));
