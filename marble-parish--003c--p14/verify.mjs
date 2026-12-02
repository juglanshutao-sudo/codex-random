import assert from 'node:assert/strict';
import fs from 'node:fs';
import {parseBoard,solve,jump,count,legal,notation} from './engine.mjs';
import {designs,build} from './examples/build-campaign.mjs';
import './evidence/spike.mjs';
const campaign=JSON.parse(fs.readFileSync(new URL('./campaign.json',import.meta.url)));
assert.deepEqual(designs.map(build),campaign);
const results=[];
for(const {name,diagram} of campaign) {
  const b=parseBoard(diagram),result=solve(b);
  assert.equal(result.status,'solved');
  assert.equal(result.path.length,count(b.start)-1);
  let s=b.start;
  for(const m of result.path) {
    assert(legal(s,m));const next=jump(s,m);assert.equal(count(next),count(s)-1);
    assert(b.basis.every(v=>count(v&s)%2===count(v&next)%2));
    assert.throws(()=>jump(next,m));s=next;
  }
  assert.equal(s,1<<b.target);
  let wins=0,losses=0;
  for(const m of b.moves.filter(m=>legal(b.start,m))) {
    const status=solve(b,jump(b.start,m)).status;
    if(status==='solved')wins++;else if(status==='unreachable')losses++;else assert.fail(status);
  }
  assert(wins&&losses);
  results.push({name,holes:b.holes.length,openingMarbles:count(b.start),winningOpenings:wins,losingOpenings:losses,visited:result.visited,route:result.path.map(m=>notation(b,m))});
}
const cloister=parseBoard(campaign[3].diagram);
assert.equal(solve(cloister,cloister.start,cloister.holes.findIndex(h=>h.label==='B4')).status,'unreachable');
assert.equal(solve(cloister,cloister.start,cloister.target,0).status,'limit');
assert.equal(solve(parseBoard('@')).path.length,0);
for(const text of ['oo','**o','o?*','ooo\n*#','*','oooooooo*','ooooooo\nooooooo\nooooooo\noo*####']) assert.throws(()=>parseBoard(text));
const gap=parseBoard('o#o*');assert.equal(gap.moves.length,0);
console.log(JSON.stringify(results,null,2));
