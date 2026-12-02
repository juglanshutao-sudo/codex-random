const assert=require('node:assert/strict'),m=require('../model.js'),c=require('../core.js');
const p=m.starter();
assert.deepEqual(m.validate(p),p);
const bad=[
 p=>p.tiles[0].id=p.tiles[1].id,p=>p.title=' ',p=>p.version=2,p=>p.tiles=[],
 p=>p.tiles[0].rows[0]='00x00000',p=>p.tiles[0].rows.pop(),p=>p.selected='missing',
 p=>p.rotate='true',p=>p.shift=1,p=>p.scale=3,p=>p.tiles[0].name='a'.repeat(29),
 p=>p.pair=['tile-1','tile-1'],p=>p.pair=['tile-2','unknown'],p=>p.title='tab\tbroke'
];
for(const mutate of bad){const q=m.starter();mutate(q);assert.throws(()=>m.validate(q));}
const full=Array(8).fill('11111111'),blank=Array(8).fill('00000000');
for (const s of [1,2,4,8]){
 assert.equal(c.compare(blank,full,s).score,1);
 assert.equal(c.compare(full,full,s).score,0);
 const repeated=Array(8).fill('10101010');
 assert.equal(c.compare(repeated,c.transform(repeated,0,1,0),s).score,0);
 const pairs=c.collection(p.tiles,s,true,true);
 assert.equal(pairs.length,15);
 assert(pairs.every((v,k)=>k===0||v.units>=pairs[k-1].units));
 for(const pair of pairs){
  const a=p.tiles[pair.i].rows,b=p.tiles[pair.j].rows;
  assert.equal(pair.score,c.compare(b,a,s).score);
  for(const [rows,w] of [[a,pair.a],[b,pair.b]])assert.deepEqual(c.coverage(c.transform(rows,w.turn,w.dx,w.dy),s),w.sums);
 }
}
console.log('PASS: schema round-trip, 14 invalid inputs, pure fills, periods, 60 symmetric collection pairs and 120 replayed witnesses.');
