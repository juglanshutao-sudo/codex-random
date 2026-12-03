import {test} from 'node:test';
import assert from 'node:assert/strict';
import {family, specimen} from '../engine.mjs';

const fixtures = {
  'cs-plate': {system:'fixed', symbols:['A'], prefix:'[',suffix:'] ',fallback:'cs-ledger'},
  'cs-ledger': {system:'numeric',symbols:['0','1'],pad:[5,'0'],negative:['(',')']},
};
test('fallback supplies digits and signs, original style supplies both outer affixes', () => {
  const f = family(fixtures);
  assert.deepEqual([-2,1,2].map(n=>specimen(f,'cs-plate',n).marker),['[(010)] ','[A] ','[00010] ']);
});
import {readFileSync} from 'node:fs';
const data = name=>family(JSON.parse(readFileSync(new URL('../examples/'+name+'.json',import.meta.url),'utf8')));
const f=data('edges');
test('WPT-style reciprocal fixed ranges can resolve before a cycle occurs',()=>{
  assert.deepEqual([1,2,3,4,5].map(n=>specimen(f,'cs-outer',n).marker),['<A> ','<B> ','<C> ','<D> ','<5> ']);
  assert.deepEqual(specimen(f,'cs-outer',5).trace.map(t=>t.reason),['unrepresentable','unrepresentable','cycle','used']);
});
test('grapheme padding preserves original code points and narrow spacing',()=>{
  const row=specimen(f,'cs-grapheme',1);
  assert.deepEqual(row.codepoints,['U+005F','U+005F','U+0065','U+0301','U+2009']);
  assert.equal(specimen(f,'cs-grapheme',-2).marker,'(🚲) ');
  assert.equal(specimen(f,'cs-grapheme',0).used,'decimal');
});
function one(d,n){return specimen(family({'cs-a':d}),'cs-a',n);}
test('additive is greedy even when a different sum exists, and handles zero explicitly',()=>{
  const d={system:'additive',additiveSymbols:[[3,'a'],[2,'b']]};
  assert.equal(one(d,4).used,'decimal');
  assert.equal(one(d,0).used,'decimal');
  assert.equal(one(d,5).representation,'ab');
});
test('cycle, unknown style, disjoint explicit ranges and sign policy',()=>{
  const d={system:'cyclic',symbols:['X','Y','Z'],range:[[null,-1],[1,3]],negative:['!'],fallback:'cs-missing'};
  assert.equal(one(d,-1).marker,'Y. ');
  assert.deepEqual(one(d,0).trace.map(t=>t.reason),['outside-range','undefined-style','used']);
  const a={system:'alphabetic',symbols:['a','b'],range:[[-3,-1]]};
  assert.equal(one(a,-3).marker,'-aa. ');
});
test('repetition is bounded before allocation; empty symbols remain valid',()=>{
  const s={system:'symbolic',symbols:['*']};
  assert.equal(one(s,512).representation.length,512);
  assert.equal(one(s,2147483647).trace[0].reason,'length-limit');
  assert.equal(one({...s,symbols:['']},2147483647).representation,'');
});
test('reject malformed descriptors rather than silently defaulting them',()=>{
  for (const d of [{system:'numeric',symbols:['x']},{system:'cyclic',symbols:['x'],pad:null},
      {system:'cyclic',symbols:['x'],range:[[3,2]]},{system:'cyclic',symbols:['\ud800']},
      {system:'fixed',symbols:['x'],negatve:['x']},{system:'additive',additiveSymbols:[[1,'x'],[1,'y']]}])
    assert.throws(()=>one(d,1));
});
import {audit} from '../audit.mjs';
test('separate exact collisions, repeated requests and canonical equivalents',()=>{
  const styles=data('accents');
  const proof=audit([1,2,3,2,4,5,6,7].map(v=>specimen(styles,'cs-accent',v)));
  assert.deepEqual(proof.collisions.map(g=>g.values),[[1,3]]);
  assert.deepEqual(proof.repeatedRequests,[{value:2,positions:[2,4]}]);
  assert.equal(proof.canonicalGroups.length,1);
  assert.deepEqual(proof.canonicalGroups[0].variants.map(g=>g.values),[[1,3],[2]]);
  assert.deepEqual(proof.canonicalGroups[0].variants[1].codepoints,['U+0065','U+0301','U+0029','U+0020']);
  assert.equal(proof.rows[1].marker,'e\u0301) ');
});
test('the same value requested twice cannot alone trigger either ambiguity check',()=>{
  const styles=data('press');
  const proof=audit([5,5].map(v=>specimen(styles,'cs-station',v)));
  assert.deepEqual(proof.collisions,[]);
  assert.deepEqual(proof.canonicalGroups,[]);
  assert.deepEqual(proof.repeatedRequests,[{value:5,positions:[1,2]}]);
});
