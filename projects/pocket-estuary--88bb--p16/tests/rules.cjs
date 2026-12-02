const assert=require('node:assert/strict');
const E=require('../engine.js');
let ties=0, expired=0, salvage=0, stockBlocked=0, playerWins=0, rivalWins=0;
for(let i=0;i<240;i++){
  const s=E.create('benchmark '+i); let won=[0,0], sold=[0,0];
  for(let d=1;d<=E.DAYS;d++){
    const alt=E.restore(E.pack(s));
    const b=s.plan.bid, limit=E.maxBid(s);
    const offer=[limit,Math.min(limit,b),Math.min(limit,b+1),0,Math.min(30,limit)][(d+i)%5];
    if(!limit && s.player.cash>0) stockBlocked++;
    if(offer===b && b>0) ties++;
    assert.ok(b<=s.rival.cash && (b===0 || s.plan.free>=s.lot.qty));
    E.seal(alt,offer===0 ? limit : 0); E.seal(s,offer);
    assert.equal(s.pending.plan.bid,alt.pending.plan.bid);
    assert.deepEqual(E.restore(E.pack(s)),s);
    if(s.pending.winner) won[s.pending.winner==='player'?0:1]+=s.lot.qty;
    const qty=Math.min(s.player.stock.length,s.lot.demand);
    E.close(s,(i%3===0?0:qty)); const rec=s.logs.at(-1);
    for(const [k,who] of ['player','rival'].entries()){
      const t=s[who], report=rec[who]; sold[k]+=report.sales.length;
      assert.ok(t.cash>=0 && t.stock.length<=E.CAPACITY);
      assert.equal(t.cash,E.CAPITAL+t.revenue-t.paid);
      assert.equal(won[k],sold[k]+t.stock.length+t.spoil+t.salvaged);
      assert.deepEqual(report.sales.map(c=>c.landed), [...report.sales].sort((a,b)=>a.landed-b.landed).map(c=>c.landed));
      assert.ok(t.stock.every(c=>d-c.landed+1<E.FISH[c.fish].life));
    }
  }
  assert.equal(s.phase,'over'); assert.equal(s.player.stock.length+s.rival.stock.length,0);
  assert.deepEqual(E.restore(JSON.parse(JSON.stringify(E.pack(s)))),s);
  assert.throws(()=>E.seal(s,0)); assert.throws(()=>E.close(s,0));
  expired+=s.player.spoil+s.rival.spoil; salvage+=s.player.salvaged+s.rival.salvaged;
  if (s.player.cash>s.rival.cash) playerWins++; if(s.rival.cash>s.player.cash) rivalWins++;
}
const start=E.create('LOW TIDE'); const initial=JSON.stringify(start);
for(const b of [-1,61,1.2,Infinity,'2',null]){assert.throws(()=>E.seal(start,b));assert.equal(JSON.stringify(start),initial);}
E.seal(start,60); const middle=JSON.stringify(start);
for(const q of [-1,5,.3]){assert.throws(()=>E.close(start,q));assert.equal(JSON.stringify(start),middle);}
assert.throws(()=>E.restore({...E.pack(start),actions:[{bid:0},{bid:1}]}));
assert.throws(()=>E.restore({...E.pack(start),version:2}));
assert.ok(ties&&expired&&salvage&&stockBlocked&&playerWins&&rivalWins);
console.log(JSON.stringify({campaigns:240,trading_days:1920,ties,expired,salvage,stockBlocked,playerWins,rivalWins},null,2));

for (const seed of ['\u200b','abc\u202e','\ud800','\u0085','\u2028','\ufe0f']) assert.throws(()=>E.create(seed));
for (const seed of ['河口-🐟','Éire 2','ぬま・27']) assert.equal(E.create(seed).seed,seed);
