import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {start,settle,weather,replay,record,initialAction,pledgeOutlook} from './engine.mjs';
const example=JSON.parse(readFileSync(new URL('./evidence/spring.json',import.meta.url)));
test('hand-calculated opening budget and a two-season promise',()=>{
 const a={tax:1,buy:2,ration:1,pledge:'quay'};
 let s=settle(start(),a);
 assert.deepEqual([s.cash,s.salt,s.quay,s.ward,s.hunger],[10,7,7,6,0]);
 const honor=settle(s,{tax:0,buy:1,ration:1,pledge:'free'});
 const broken=settle(s,{tax:1,buy:1,ration:1,pledge:'free'});
 assert.equal(honor.quay,9);assert.equal(broken.quay,4);
 assert.deepEqual(record(replay(record(honor))),record(honor));
});
test('route fixture, tamper, more actions after close, wrong action/seed',()=>{
 const s=replay(example);assert.equal(s.ending,'accord');
 assert.throws(()=>replay({...example,result:[]}),/不一致/);
 assert.throws(()=>replay({...example,actions:[...example.actions,initialAction()]}));
 for(const n of [NaN,-1,1000000,0.2]) assert.throws(()=>start(n));
 assert.throws(()=>settle(start(),{...initialAction(),buy:3}));
 assert.throws(()=>settle(s,initialAction()),/闭会/);
});
test('shortage, insolvent draft and no last-turn promises',()=>{
 let s=start();
 while(!s.ending) s=settle(s,{tax:1,buy:0,ration:0,pledge:'free'});
 assert.equal(s.ending,'hunger'); assert.ok(s.turn<6);
 assert.throws(()=>settle({...start(),cash:0},{tax:0,buy:2,ration:0,pledge:'free'}),/不足/);
 assert.throws(()=>settle({...start(),turn:5},{...initialAction(),pledge:'quay'}),/无效/);
});
test('seeded games conserve money and salt, terminate, and replay',()=>{
 const events=new Set(),endings=new Set();
 for(let i=0;i<600;i++) {
  let s=start(i),r=i+1;
  const pick=n=>(r=(Math.imul(r,1664525)+1013904223)>>>0,(r>>>12)%n);
  while(!s.ending){
   const w=weather(s);events.add(w.title);
   const a={tax:pick(3),buy:pick(3),ration:pick(3),pledge:s.turn===5?'free':['free','quay','ward'][pick(3)]};
   if(s.cash+w.ships*(a.tax+1)<4+a.buy*w.price){a.tax=2;a.buy=0;}
   const next=settle(s,a), e=next.log.at(-1);
   assert.equal(next.cash,s.cash+e.income-e.cost-4);assert.equal(next.salt,s.salt+2*a.buy-e.served);
   assert.ok(next.cash>=0&&next.salt>=0&&next.turn<=6);
   assert.deepEqual(replay(record(next)),next);
   s=next;
  }
  endings.add(s.ending);
 }
 assert.equal(events.size,6);assert.equal(endings.size,6);
});

test('record requires its own explicit numeric seed, including valid zero',()=>{
 const blank=record(start(0));assert.deepEqual(replay(blank),start(0));
 const {seed,...missing}=example;
 for(const invalid of [missing,{...blank,seed:null},{...blank,seed:'0'},Object.assign(Object.create({seed:0}),missing)]){
   assert.throws(()=>replay(invalid),/种子/);
 }
});
test('five scenarios are seed-blind and agree with exhaustive candidate budgets',()=>{
 let checked=0, constrained=0;
 for(let seed=0;seed<25;seed++){
  let s=start(seed);
  for(let turn=0;turn<5;turn++){
   const after=settle(s,{tax:1,buy:0,ration:1,pledge:turn%2?'ward':'quay'});
   if(after.ending) break;
   const rows=pledgeOutlook(after);
   assert.deepEqual(rows,pledgeOutlook({...after,seed:999999}));
   for(const {market,plan} of rows){
    const viable=[];
    for(let tax=0;tax<=2;tax++)for(let buy=0;buy<=2;buy++)for(let ration=0;ration<=2;ration++){
     const cash=after.cash+market.ships*(tax+1)-4-market.price*buy;
     const served=Math.min(after.salt+buy*2,market.need+ration-1);
     const met=after.pledge==='quay'?tax===0:served>market.need;
     if(cash<0||served<market.need||!met)continue;
     const quay=after.quay+1-tax+(after.pledge==='quay'?2:0);
     const ward=after.ward+Number(served>market.need)+(after.pledge==='ward'?2:0);
     if(quay>0&&ward>0)viable.push([tax,buy]);
    }
    assert.deepEqual(plan?[plan.tax,plan.buy]:null, viable[0]??null);
    if(!plan) constrained++;
    checked++;
   }
   s=after;
  }
 }
 assert.ok(checked>200&&constrained>0);
});
