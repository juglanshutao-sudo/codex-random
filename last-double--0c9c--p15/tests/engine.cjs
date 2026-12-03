const assert=require('node:assert/strict'), G=require('../engine.js');
const b=G.make('handout');
assert.deepEqual([b.scores,b.turn,b.open],[[2,0],0,7]);
const choices=G.rank(b);
console.log('Handout and greedy margins',choices.options.map(o=>[G.label(b.edges[o.id]),o.score,o.value]));
assert.equal(choices.options[0].id,16);
for (const [first,expected] of [[15,[4,4]],[16,[6,2]]]){
  const p=G.make('handout'); G.place(p,first);
  const line=[first];
  while(p.open){const e=G.rank(p).options[0].id;G.place(p,e);line.push(e);}
  console.log('Line',line.join(','),'score',p.scores);assert.deepEqual(p.scores,expected);
}
for (const key of Object.keys(G.positions)) {
  const p=G.make(key);
  while(p.open) { const r=G.rank(p); assert.equal(r.exact,p.open<=14); G.place(p,r.options[0].id); }
  assert.equal(p.scores[0]+p.scores[1],p.w*p.h);
  assert.throws(()=>G.place(p,0));
}
console.log('Small empty-board value',G.rank(G.make('small')).options[0].value);
