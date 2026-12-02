import {strict as assert} from 'node:assert';
import {DEALS} from '../src/deals.mjs';
import {solve,analyze,replay,compatible,bits} from '../src/solver.mjs';
function* orders(arr) {
  if(!arr.length)yield [];
  for(let i=0;i<arr.length;i++)for(const suffix of orders(arr.filter((_,j)=>i!==j)))yield [arr[i],...suffix];
}
function slowTrace(d,order) {
  let result='';
  for(let i=0;i<order.length;i++) {
    const card=order[i],lead=d.leads[i];
    if(card[0]!==lead[0] && order.slice(i).some(c=>c[0]===lead[0]))return null;
    result+=card[0]===lead[0] && card.charCodeAt(1)>lead.charCodeAt(1)?'W':'L';
  }
  return result;
}
const rows=[];
for (const d of DEALS) {
 const b=solve(d), truth=new Map();
 for(const path of orders(d.hand)) {
    const p=slowTrace(d,path);
    if(p)truth.set(p,(truth.get(p)||0)+1);
 }
 assert.equal(b.size,truth.size);
 const trials=[];let maskCount=0;
 for (const [target,count] of truth) {
   let v=b.get(target);
   assert.equal(v.count,count);
   assert.equal(slowTrace(d,v.route),target);
   assert.equal(replay(d,v.route).pattern,target);
   let costs=[],masks=[],witnesses={};
   for(let m=0;m<2**target.length;m++) {
     const indexes=[];
     for(let i=0;i<target.length;i++)if(Math.floor(m/2**i)%2)indexes.push(i);
     const matches=[...truth.keys()].filter(r=>indexes.every(i=>r[i]===target[i]));
     assert.deepEqual(compatible(b,target,m).sort(),matches.sort());
     maskCount++;
     if(matches.length===1){costs.push(indexes.length);masks.push(m);}
   }
   const min=Math.min(...costs), optimal=masks.filter((m,i)=>costs[i]===min);
   assert.deepEqual(analyze(b,target),{minimum:min,masks:optimal});
   for(const m of optimal){
     witnesses[m]=[];
     for(let i=0;i<target.length;i++)if(m&(1<<i)) {
       const alt=compatible(b,target,m^(1<<i)).find(r=>r!==target);
       assert.ok(alt && slowTrace(d,b.get(alt).route)===alt);
       witnesses[m].push({removed:i+1,alternative:alt,route:b.get(alt).route});
     }
   }
   trials.push({target,count,route:v.route,min,optimal,witnesses});
 }
 rows.push({id:d.id,distinct:b.size,legalOrders:[...truth.values()].reduce((a,b)=>a+b,0),maskChecks:maskCount,trials});
}
assert.ok(rows.every(r=>r.trials.some(t=>t.count>1 && t.optimal.length>1)));
assert.throws(()=>replay(DEALS[0],['R8']),/Illegal/);
assert.throws(()=>replay({...DEALS[0],hand:DEALS[0].leads},[]),/Invalid/);
console.log(JSON.stringify(rows,null,2));
