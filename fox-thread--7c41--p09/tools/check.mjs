import assert from 'node:assert/strict';
import {braid,solve,audit,allowed,hint,nextHint,dyeProof,empty} from '../engine.mjs';
import {newGame,play,restore,reconstruct} from '../game.mjs';
import {plates} from '../plates.mjs';
// Independent reference: transport an initial tuple down the signed braid,
// reflecting the under-colour in the over-colour. Check cyclic closure.
// Recover arc labels by walking each lane backwards to its most recent undercut.
function reference(n,w) {
  function upstream(r,c){
    const seen=new Set();
    for (;;) {
      const id=r*n+c;
      if(seen.has(id))return 'ring'+Math.min(...seen);
      seen.add(id);
      r=(r+w.length-1)%w.length;
      const l=Math.abs(w[r])-1;
      if(c!==l && c!==l+1)continue;
      c=c===l?l+1:l;
      if(c===(w[r]>0?l+1:l))return 'cut'+r;
    }
  }
  const ids=Array.from({length:n*w.length},(_,i)=>upstream(Math.floor(i/n),i%n));
  const arcs=[...new Set(ids)], answers=[];
  for(let code=0;code<3**n;code++){
    const head=Array.from({length:n},(_,i)=>Math.floor(code/3**i)%3);
    const lanes=head.slice(),nodes=[];
    for(const g of w){
      nodes.push(...lanes);
      const l=Math.abs(g)-1, [a,b]=lanes.slice(l,l+2);
      [lanes[l],lanes[l+1]]=g>0?[(2*a-b+3)%3,a]:[b,(2*b-a+3)%3];
    }
    if(lanes.some((x,i)=>x!==head[i]))continue;
    const answer=arcs.map(id=>nodes[ids.indexOf(id)]);
    assert(nodes.every((v,i)=>v===answer[arcs.indexOf(ids[i])]));
    answers.push(answer);
  }
  return answers;
}
let cases=0;
const sig=rows=>rows.map(x=>x.join('')).sort();
function compare(n,w){
  const m=braid(n,w);
  assert.deepEqual(sig(solve(m,[],undefined,false)),sig(reference(n,w)));cases++;
}
for(let n=2;n<=3;n++){
  const alphabet=Array.from({length:n-1},(_,i)=>i+1).flatMap(x=>[x,-x]);
  function walk(word){if(word.length)compare(n,word);if(word.length<4)alphabet.forEach(s=>walk([...word,s]))}
  walk([]);
}
const trefoil=plates[0].model;
assert.equal(solve(trefoil,[],undefined,false).length,9);
assert.equal(solve(trefoil).length,6);
assert.equal(solve(trefoil,[{kind:'is',arc:0,colour:0},{kind:'is',arc:0,colour:2}]).length,0);
assert.equal(audit(trefoil,[],[1,1,1]).won,false);
assert(audit(trefoil,[],[0,0,2]).status.includes('clash'));
// Check each displayed rejection by enumerating raw assignments. This oracle
// does not run the constraint solver or its domain-propagation rules.
function checkReasons(model,arc,claim){
  const trials=Array.from({length:3**(model.count-1)},(_,code)=>
    Array.from({length:model.count},(_,i)=>{
      if(i===arc)return claim.colour;
      const value=code%3;code=Math.floor(code/3);return value;
    }));
  function matches(v,f){
    if(f.kind==='palette')return new Set(v).size===3;
    if(f.kind==='crossing'){
      const dyes=new Set(model.crossings[f.j].map(i=>v[i]));
      return dyes.size===1 || dyes.size===3;
    }
    const equal=v[f.q.arc]===f.q.colour;
    return f.q.kind==='is'?equal:!equal;
  }
  const possible=facts=>trials.some(v=>facts.every(f=>matches(v,f)));
  assert.equal(possible(claim.facts),false);
  for(const f of claim.facts)assert(possible(claim.facts.filter(other=>other!==f)));
}
const reports=plates.map(p=>{
  compare(p.model.strands,p.model.word);
  const ref=reference(p.model.strands,p.model.word).filter(a=>new Set(a).size===3);
  const check=clues=>ref.filter(a=>a.every((v,i)=>allowed(clues,i,v)));
  const [answer]=check(p.clues);assert.equal(check(p.clues).length,1);
  assert.deepEqual(solve(p.model,p.clues),[answer]);
  const drops=p.clues.map((_,k)=>check(p.clues.filter((_,j)=>j!==k)).length);
  assert(drops.every(x=>x>1));
  assert(audit(p.model,p.clues,answer).won);
  let g=newGame();
  for(let i=0;i<answer.length;i++)g=play(p,g,i,answer[i]);
  assert.deepEqual(reconstruct(p,g),answer);
  assert.deepEqual(reconstruct(p,g,0),empty(p.model,p.clues));
  const last=g.actions.at(-1);g.cursor--;
  const alternate=play(p,g,last.arc,(last.colour+1)%3);
  assert.equal(alternate.actions.length,alternate.cursor);
  assert.deepEqual(hint(p.model,p.clues,answer),'All crossings agree. This plate is complete.');
  const partial=empty(p.model,p.clues);
  let checkedRejections=0;
  while(partial.includes(-1)){
    const {arc}=nextHint(p.model,p.clues,partial);assert(arc>=0 && partial[arc]===-1);
    const proof=dyeProof(p.model,p.clues,partial,arc);
    assert.deepEqual(proof.filter(h=>h.possible).map(h=>h.colour),[answer[arc]]);
    for(const claim of proof.filter(h=>!h.possible)){
      checkReasons(p.model,arc,claim);checkedRejections++;
    }
    partial[arc]=answer[arc];
  }
  return {checkedRejections,plate:p.title,crossings:p.model.word.length,arcs:p.model.count,unclued:ref.length,unique:1,withoutEachClue:drops,solution:answer};
});
const bad=JSON.stringify({version:1,plate:0,games:[{actions:[{arc:0,colour:2}],cursor:1},...plates.slice(1).map(newGame)]});
assert.deepEqual(restore(bad,plates).games[0],newGame());
assert.equal(restore('broken',plates).plate,0);
console.log(JSON.stringify({reference:'Boundary propagation + independent backward arc tracing',signedBraidCases:cases,trefoil:{all:9,trivial:3,nontrivial:6},contradictoryClueSolutions:0,plates:reports},null,2));
