const assert=require('node:assert/strict'), game=require('../engine.js');
function brute(cards,alphabet,evidence){
  const moves=[];
  cards.forEach((line,card)=>line.forEach(out=>alphabet.filter(s=>!line.includes(s)).forEach(into=>{
    const move={card,out,into};
    const next=game.replace(cards,move,alphabet);
    if(evidence.every(({a,b})=>next[a].filter(x=>next[b].includes(x)).length===1)) moves.push(move);
  })));
  return moves;
}
let checks=0,variants=new Set();
for(const level of [0,1,2]) for(let i=0;i<100;i++){
  const seed='试印 '+i;
  const p=game.make(seed,level),n=p.cards.length;
  assert.deepEqual(p,game.make(seed,level));
  assert.equal(p.pairs.length,n*(n-1)/2);
  assert(p.cards.every(line=>new Set(line).size===p.order+1));
  const broken=p.pairs.filter(pair=>pair.marks.length!==1);
  assert.equal(broken.length,2*p.order-1);
  const candidates=game.solutions(p.cards,p.alphabet);
  assert.equal(candidates.length,1);
  assert.deepEqual(candidates,brute(p.cards,p.alphabet,p.pairs));
  assert(game.inspect(game.replace(p.cards,candidates[0],p.alphabet)).every(pair=>pair.marks.length===1));
  if(i<8){
    const partial=[p.pairs[i],broken[0]];
    assert.deepEqual(game.solutions(p.cards,p.alphabet,partial),brute(p.cards,p.alphabet,partial));
  }
  variants.add(JSON.stringify(p.cards));checks++;
}
assert.equal(variants.size,checks);
for(const seed of ['', '  ', 'a'.repeat(41), null]) assert.throws(()=>game.make(seed));
assert.throws(()=>game.make('s',3));assert.throws(()=>game.plane(4));
const toy=[[0,1],[2,3]];
assert.equal(game.solutions(toy,[0,1,2,3]).length,8);
assert.throws(()=>game.replace(toy,{card:0,out:0,into:1},[0,1,2,3]));
console.log(JSON.stringify({seededCases:checks,distinctDecks:variants.size,fullBruteAgreement:checks,partialBruteAgreement:24,ambiguousToySolutions:8,invalidInputsRejected:7},null,2));
