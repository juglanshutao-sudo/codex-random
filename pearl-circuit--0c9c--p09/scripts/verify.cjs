const assert=require('node:assert/strict');
const fs=require('node:fs');
const E=require('../engine.js');require('../levels.js');
function marks(g,pairs){
  const keys=new Set(pairs.map(([a,b])=>[Math.min(a,b),Math.max(a,b)].join('/')));
  return g.edges.map(([a,b])=>+keys.has([a,b].join('/')));
}
function check(n,clues,segments){const g=E.model(n,clues);return E.inspect(g,marks(g,segments));}
const square=[[0,1],[1,5],[5,4],[4,0]], second=[[10,11],[11,15],[15,14],[14,10]];
assert(check(4,'.'.repeat(16),square).solved);
assert(!check(4,'.'.repeat(16),[...square,...second]).solved);
assert(!check(4,'.'.repeat(16),square.slice(1)).solved);
assert(!check(4,'B'+'.'.repeat(15),square).solved);
assert(check(4,'B'+'.'.repeat(15),square).problems.some(p=>p[1]==='black-neighbors'));
assert(check(4,'W'+'.'.repeat(15),square).problems.some(p=>p[1]==='white-straight'));
assert(check(4,'.'.repeat(16),[[5,1],[5,4],[5,6]]).problems.some(p=>p[1]==='branch'));
const wide=[[0,1],[1,2],[2,3],[3,4],[4,9],[9,8],[8,7],[7,6],[6,5],[5,0]];
assert(check(5,'..W'+'.'.repeat(22),wide).problems.some(p=>p[1]==='white-neighbors'));
assert(check(5,'.W'+'.'.repeat(23),wide).solved);
assert.equal(E.solve(E.model(3,'.........')).solutions.length,2);
assert.equal(E.solve(E.model(3,'W........')).solutions.length,0);
const report=PEARL_LEVELS.map(p=>{
  const g=E.model(p.n,p.clues), {solutions,branches}=E.solve(g);
  assert.equal(solutions.length,1,p.title);
  const line=g.edges.map(([a,b,i])=>Number(!!(solutions[0][a]&E.dirs[i])));
  assert(E.inspect(g,line).solved);
  return {title:p.title,grid:p.n,pearls:g.patterns.length,solutions:solutions.length,branches,segments:line.filter(Boolean).length};
});
console.log(JSON.stringify({checks:'single loop, two loops, open path, branch, black extension, white turn and neighbors, solution multiplicity sentinels',levels:report},null,2));
