const assert=require('node:assert/strict');
const p=require('./model');
const d=p.sample(), rows=p.report(d);
assert.equal(rows.length,30);assert.equal(rows.filter(r=>r.bad).length,5);
assert.ok(!rows.some(r=>r.ai===r.bi));
const compare=()=>p.compare(d,0,1).rows[0],a=d.cards[0].lines.ridge,b=d.cards[1].lines.ridge;
a.rs=.5;b.ls=-.25;let q=compare();assert.equal(q.gap,.375);
let n=0;
for(const sa of [-2,-.5,0,.15,2])for(const sb of [-1,-.25,0,.8]){
 a.rs=sa;b.ls=sb;
 for(const delta of [-2,0,1]){
  a.right=20+delta;b.left=20;
  const row=compare();let best=-1;
  for(let i=-10;i<=10;i++)for(let j=-10;j<=10;j++)best=Math.max(best,Math.abs(a.right+a.rs*i/20-b.left-b.ls*j/20));
  assert.ok(Math.abs(row.gap-best)<1e-9);n++;
 }
}
a.rs=b.ls=0;a.right=21;b.left=20;d.tolerance=1;assert.equal(compare().bad,false);
delete d.cards[0].lines.ridge;assert.equal(compare().missing,true);
assert.throws(()=>p.check({...d,width:Infinity}));assert.throws(()=>p.check({...d,cards:[]}));
console.log('30 directed pairs, 5 failed; '+n+' independent offset-grid comparisons; threshold equality, missing registration and invalid geometry checked.');
for(const base of [0,72]){
  const deck=p.sample();deck.layers[1].base=base;
  deck.cards.push(p.card('新景',deck.layers));
  assert.equal(p.check(deck).cards.at(-1).lines.shore.mid,base);
}
