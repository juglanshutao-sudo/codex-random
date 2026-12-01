import assert from 'node:assert/strict';
import {solids, defaultTree, pose, sub, intersectionArea, validTree, overlaps} from '../geometry.mjs';
const dist=(a,b)=>Math.hypot(...sub(a,b));
const results={};
for(const [name,mesh] of Object.entries(solids)){
  let drift=0,stretch=0,flat=0,trees=0,overlapCount=0,overlapExample=null;
  for(let mask=0;mask<1<<mesh.edges.length;mask++){
    const tree=mesh.edges.filter((_,i)=>mask&(1<<i)).map(e=>e.id);
    if(!validTree(mesh,tree))continue;
    trees++;
    const hit=overlaps(mesh,tree);
    if(hit.length){overlapCount++;if(!overlapExample)overlapExample={tree,hit};}
    for(let step=0;step<=10;step++){
      const panels=pose(mesh,tree,step/10);
      for(const e of mesh.edges.filter(e=>tree.includes(e.id)))for(const v of e.ends)
        drift=Math.max(drift,dist(panels[e.a][mesh.faces[e.a].indexOf(v)],panels[e.b][mesh.faces[e.b].indexOf(v)]));
      mesh.faces.forEach((f,i)=>f.forEach((v,k)=>{const j=(k+1)%f.length;
        stretch=Math.max(stretch,Math.abs(dist(panels[i][k],panels[i][j])-dist(mesh.vertices[v],mesh.vertices[f[j]])));
        if(step===10)flat=Math.max(flat,Math.abs(panels[i][k][2]));
      }));
    }
  }
  assert.equal(trees,384);assert.ok(Math.max(drift,stretch,flat)<1e-9);
  results[name]={trees,frames:trees*11,drift,stretch,flat,overlapCount,overlapExample,defaultHits:overlaps(mesh,defaultTree)};
}
const square=(x,y)=>[[x,y],[x+1,y],[x+1,y+1],[x,y+1]];
assert.equal(intersectionArea(square(0,0),square(1,0)),0);
assert.equal(intersectionArea(square(0,0),square(.5,.5)),.25);
assert.equal(results.cube.overlapCount,0);assert.ok(results.oblique.overlapCount>0);
console.log(JSON.stringify(results,null,2));
