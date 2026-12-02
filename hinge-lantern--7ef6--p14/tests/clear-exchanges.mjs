import assert from 'node:assert/strict';
import {solids,validTree,overlaps,clearExchanges} from '../geometry.mjs';
// Independent adjacency oracle: enumerate all legal trees, compare their edge sets.
const summary={};
for(const [name,mesh] of Object.entries(solids)){
  const lines=mesh.edges.map(e=>e.id),all=[];
  for(let mask=0;mask<1<<lines.length;mask++){
    const tree=lines.filter((_,i)=>mask&(1<<i));
    if(validTree(mesh,tree))all.push({tree,hits:overlaps(mesh,tree).length});
  }
  const bad=all.filter(row=>row.hits),good=all.filter(row=>!row.hits);
  const counts=[];
  for(const {tree} of bad){
    const expected=good.filter(other=>other.tree.filter(id=>!tree.includes(id)).length===1)
      .map(other=>other.tree.join('/')).sort();
    const input=tree.slice(),got=clearExchanges(mesh,tree);
    assert.deepEqual(tree,input);
    assert.deepEqual(got.map(s=>s.tree.slice().sort().join('/')).sort(),expected);
    assert.ok(got.every((s,i)=>s.panels.length===6&&tree.includes(s.release)&&!tree.includes(s.join)&&(!i||got[i-1].boxArea<=s.boxArea)));
    assert.ok(got.length);counts.push(got.length);
  }
  summary[name]={clearTrees:good.length,overlappingTrees:bad.length,oneMoveClearOptions:counts.length?{min:Math.min(...counts),max:Math.max(...counts),total:counts.reduce((a,b)=>a+b)}:null};
}
console.log(JSON.stringify(summary,null,2));
