'use strict';
const assert=require('node:assert/strict');
const E=require('../engine');
const policies=['pass','fixed5','fixed8','fixed11','collection'];
function limit(s,policy){
  if(policy==='pass')return 0;
  if(policy.startsWith('fixed'))return Number(policy.slice(5));
  const id=s.order[s.round],l=E.lots[id],counts=E.live(s,0).counts;
  const lowest=Math.min(...counts),need=counts[l.glaze]===lowest;
  const left=s.order.slice(s.round+1),scarce=left.filter(i=>E.lots[i].glaze===l.glaze).length;
  const projected=need? (scarce===0?4:2):0;
  const option=Math.max(l.base+projected,E.marginal(s,0,id));
  return Math.min(s.cash[0], Math.floor(option*1.85));
}
function play(seed,policy){
  const s=E.newSale(seed);let steps=0;
  while(s.phase!=='end'){
    const a=s.phase==='sold'?'next':s.price+1<=Math.min(s.cash[0],limit(s,policy))?s.price+1:'pass';
    E.apply(s,a);assert(++steps<600);
    assert(s.cash.every(x=>Number.isInteger(x)&&x>=0));
    assert.equal(s.cash.reduce((a,b)=>a+b,0)+s.sales.reduce((a,l)=>a+l.price,0),108);
  }
  const restored=E.restore(JSON.parse(JSON.stringify(E.record(s))));assert.deepEqual(restored,s);
  assert.equal(new Set(s.order).size,9);
  assert.equal(s.sales.length,9);
  for(const sale of s.sales){
    let last=0,exited=new Set();
    for(const e of sale.trail){
      assert(!exited.has(e.seat));
      if(e.amount){assert(e.amount>last);last=e.amount;}else exited.add(e.seat);
    }
    assert.equal(last,sale.price);
  }
  const scores=[0,1,2].map(i=>E.live(s,i).total);
  return {seed,policy,scores,spent:36-s.cash[0],owned:s.items[0].length,
    win:scores[0]===Math.max(...scores),solo:scores[0]>Math.max(...scores.slice(1)),bonus:E.live(s,0).bonus};
}
if(require.main===module){
  const rows=[];for(let n=1;n<=120;n++)for(const p of policies)rows.push(play('MARKET-'+n,p));
  assert.throws(()=>E.restore({format:'last-lot/1',seed:'x',actions:[99]}));
  assert.throws(()=>E.restore({format:'last-lot/1',seed:'x',actions:['next']}));
  assert.throws(()=>E.restore({format:'last-lot/1',seed:'x',actions:['<img>']}));
  const fs=require('fs');
  if(process.argv.includes('--rows'))process.stdout.write(rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
  else {
    const result={};for(const p of policies){const a=rows.filter(r=>r.policy===p);result[p]={markets:a.length,winsIncludingTie:a.filter(r=>r.win).length,soleWins:a.filter(r=>r.solo).length,meanScore:+(a.reduce((sum,r)=>sum+r.scores[0],0)/a.length).toFixed(3)};}
    console.log(JSON.stringify(result,null,2));
  }
}
module.exports={limit,play};
