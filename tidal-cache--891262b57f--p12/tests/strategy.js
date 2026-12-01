/* Independent fixed-budget feasibility oracle, using candidate bitsets. */
const assert=require("node:assert/strict");
const E=require("../engine"), boards=require("../boards"), S=require("../strategy");
let histories=0, branches=0, rescued=0, risky=0;
function truth(rows,ids) {
  const masks=rows.map(row=>{
    const groups=new Map();
    ids.forEach((site,i)=>{const a=row[site];groups.set(a,(groups.get(a)??0)|(1<<i));});
    return groups;
  });
  const cache=new Map();
  function possible(mask,allowance) {
    if ((mask&(mask-1))===0) return true;
    if (allowance===0) return false;
    const key=mask+"-"+allowance;
    if (cache.has(key)) return cache.get(key);
    const works=masks.some(groups=>{
      const parts=[...groups.values()].map(part=>part & mask).filter(Boolean);
      return parts.length>1 && parts.every(part=>possible(part,allowance-1));
    });
    cache.set(key,works);return works;
  }
  return {masks,possible};
}
function popcount(n){let k=0;for(;n;n&=n-1) k++;return k;}
for(let l=0;l<3;l++) for(let seed=0;seed<8;seed++){
  const c=E.makeCase(boards,l,seed),{masks,possible}=truth(c.rows,c.candidates),visited=new Set();
  function visit(obs,mask) {
    const id=mask+"-"+obs.map(o=>o.q).sort().join(",");
    if(visited.has(id))return;visited.add(id);
    const chosen=obs.length?obs.at(-1).q:0;
    const data=S.investigate(c.rows,c.candidates,obs,c.budget,chosen);
    assert.equal(data.count,popcount(mask));assert.equal(data.remaining,c.budget-obs.length);
    assert.ok(possible(mask,data.depth));
    if(data.depth)assert.equal(possible(mask,data.depth-1),false);
    assert.equal(data.depth<=data.remaining,possible(mask,data.remaining));histories++;
    if(data.depth>data.remaining) risky++;
    if(data.best){
      const b=data.best;
      assert.equal(b.cost,data.depth);
      assert.ok(obs.every(o=>o.q!==b.q));
      assert.ok(b.branches.length>=2);
      for(const part of b.branches){
        const subgroup=mask & masks[b.q].get(part.answer);
        assert.equal(popcount(subgroup),part.count);
        assert.ok(possible(subgroup,part.extra));
        if(part.extra)assert.equal(possible(subgroup,part.extra-1),false);
        branches++;
      }
    } else assert.equal(data.count,1);
    if(obs.length===c.budget || data.count===1) return;
    for (let q=0;q<9;q++) if(!obs.some(o=>o.q===q)) {
      for(const [answer,group] of masks[q]){
        const next=mask & group;
        if(next)visit([...obs,{q,answer}],next);
      }
    }
  }
  visit([],(1<<c.candidates.length)-1);
  for(const site of c.candidates){
    const obs=[];
    while(true) {
      const d=S.investigate(c.rows,c.candidates,obs,c.budget,0);
      if(d.count===1)break;
      assert.ok(d.best && obs.length<c.budget);
      const q=d.best.q;obs.push({q,answer:c.rows[q][site]});
    }
    assert.deepEqual(E.remain({...c,target:site},obs.map(o=>o.q)),[site]);rescued++;
  }
}
const c=E.makeCase(boards,0,24),full=S.investigate(c.rows,c.candidates,[],c.budget,8);
assert.equal(full.chosen.branches.length,1);assert.equal(full.chosen.cost,3);
assert.throws(()=>S.investigate(c.rows,c.candidates,[{q:0,answer:974}],2,0));
console.log(JSON.stringify({certifiedPublicHistories:histories,independentlyCheckedBranches:branches,overBudgetHistories:risky,winningGuidedPaths:rescued,orientedCharts:24}));
