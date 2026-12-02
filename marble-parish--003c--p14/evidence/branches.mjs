// An independent oracle plays on rectangular ASCII strings, including blocked
// cells, and enumerates forward from each candidate next jump.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {branchOutcome,compareJumps,notation,occupied,parseBoard} from '../engine.mjs';

function oracle(diagram) {
  const rows=diagram.split('\n'),width=rows[0].length,height=rows.length;
  const initial=rows.join('').replace('*','.').replace('@','o');
  const label=i=>String.fromCharCode(65+i%width)+(Math.floor(i/width)+1);
  function following(s) {
    const next=new Map();
    for(let i=0;i<s.length;i++) if(s[i]==='o') {
      for(const [dx,dy] of [[0,1],[1,0],[0,-1],[-1,0]]) {
        const x=i%width+2*dx,y=Math.floor(i/width)+2*dy;
        const mid=i+dy*width+dx,end=y*width+x;
        if(x<0 || y<0 || x>=width || y>=height || s[mid]!=='o' || s[end]!=='.') continue;
        const child=[...s];child[i]='.';child[mid]='.';child[end]='o';
        next.set(label(i)+' → '+label(end),child.join(''));
      }
    }
    return next;
  }
  function endpoints(s) {
    const found=new Set(),seen=new Set([s]);
    for (const node of seen) {
      const first=node.indexOf('o');
      if(first===node.lastIndexOf('o')) found.add(label(first));
      else for(const child of following(node).values()) seen.add(child);
    }
    return [...found].sort();
  }
  const branches=new Map([...following(initial)].map(([move,s])=>[move,endpoints(s)]));
  return {branches,endpoints:endpoints(initial)};
}
const fixtures=[...JSON.parse(fs.readFileSync(new URL('../campaign.json',import.meta.url))),
  {name:'Already solved',diagram:'@'}, {name:'Isolated',diagram:'o#*'}, {name:'No further jumps',diagram:'o#o*'}];
const stats={branches:0,limitedReports:0,confirmedWinsWhilePartial:0,undeterminedBranches:0};
for(const {diagram,name} of fixtures) {
  const b=parseBoard(diagram),oracleResult=oracle(diagram);
  const labels=mask=>b.holes.filter((_,i)=>occupied(mask,i)).map(h=>h.label).sort();
  const report=compareJumps(b);
  assert(report.complete);assert.deepEqual(labels(report.endpoints),oracleResult.endpoints);
  assert.equal(report.branches.length,oracleResult.branches.size);
  for(const br of report.branches){
    const expected=oracleResult.branches.get(notation(b,br.move));
    assert.deepEqual(labels(br.endpoints),expected);
    stats.branches++;
  }
  console.log(name,report.expanded,'expanded;',oracleResult.endpoints.join(', ')||'no singleton');
  for(const limit of [0,1,2,4,8,20,60,120]){
    const partial=compareJumps(b,b.start,limit);
    assert(partial.expanded<=limit);
    if(!partial.complete) stats.limitedReports++;
    for(const br of partial.branches){
      const expected=oracleResult.branches.get(notation(b,br.move));
      const reported=labels(br.endpoints);
      assert(reported.every(c=>expected.includes(c)));
      if(br.complete) assert.deepEqual(reported,expected);
      for(const [target,h] of b.holes.entries()) {
        const result=branchOutcome(br,target);
        if (result==='winning') {
          assert(expected.includes(h.label));
          if (!br.complete) stats.confirmedWinsWhilePartial++;
        }
        if(result==='losing') assert(!expected.includes(h.label));
        if(result==='undetermined') {assert(!br.complete);stats.undeterminedBranches++;}
      }
    }
  }
}
const hardDiagram='#ooo#\noo.o@\nooooo\nooooo\noooo#';
const hard=parseBoard(hardDiagram),hardOracle=oracle(hardDiagram),limited=compareJumps(hard);
assert.equal(limited.expanded,60000);
assert.equal(limited.complete,false);
for(const br of limited.branches) {
  const expected=hardOracle.branches.get(notation(hard,br.move));
  const reported=hard.holes.filter((_,i)=>occupied(br.endpoints,i)).map(h=>h.label).sort();
  assert(reported.every(c=>expected.includes(c)));
  if(br.complete) assert.deepEqual(reported,expected);
  if(!br.complete && branchOutcome(br,hard.target)==='winning') stats.confirmedWinsWhilePartial++;
}
assert.deepEqual(limited.branches.map(br=>branchOutcome(br,hard.target)),['winning','winning','undetermined']);
console.log('22-hole bounded example: 60000 expanded, two confirmed winning jumps and one undetermined.');
assert(stats.limitedReports && stats.confirmedWinsWhilePartial && stats.undeterminedBranches);
console.log(JSON.stringify(stats));
