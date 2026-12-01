import assert from 'node:assert/strict';
import {test} from 'node:test';
import {routes,seasons,start,step,audit,outlook} from '../engine.mjs';
import {solve} from './solve.mjs';

const sum=a=>a.reduce((x,y)=>x+y,0);
const quiet={water:3,cap:7,cistern:[4,0,0,0],spring:[1,0,0,0],needs:[[0,0,0,0],[2,0,0,0],[0,0,0,0],[1,0,0,0]]};
test('入塘先受容量限制，然后才取用；季末尚在途的水仍记账',()=>{
  let s=start(quiet);
  const q=outlook(s,quiet,0,3);
  assert.deepEqual(q.map(d=>d.stock),[4,3,3,2]);
  s=step(s,quiet,0,3);assert.equal(s.stock[0],5);assert.equal(s.spill,2);
  s=step(s,quiet);assert.equal(s.stock[0],3);
  s=step(s,quiet);s=step(s,quiet,3,1);
  assert.equal(s.outcome,'win');assert.equal(s.queue[0].due,7);assert.equal(audit(s),0);
});
test('拒绝无库存、超限、坏动作以及终局后操作；输入状态不被改写',()=>{
  let s=start({...quiet,water:0,spring:[0,0,0,0]});
  for(const a of [[0,1],[0,0],[-1,2],[0,4],[4,1],[0,.5],['0',1]]) assert.throws(()=>step(s,quiet,...a));
  const copy=structuredClone(s);step(s,quiet);assert.deepEqual(s,copy);
  for(let i=0;i<4;i++) s=step(s,quiet);
  assert.throws(()=>step(s,quiet));
});
test('三季都可通关；仅等待均导致可定位的缺水',()=>{
  for(const l of seasons){
    let s=start(l);const {actions}=solve(l);assert.equal(actions.length,l.needs.length);
    for(const a of actions){s=step(s,l,...a);assert.equal(audit(s),0);}
    assert.equal(s.outcome,'win');assert.equal(s.used,sum(l.needs.flat()));
    s=start(l);while(!s.outcome)s=step(s,l);
    assert.equal(s.outcome,'loss');assert.ok(sum(s.missing)>0);
  }
});
test('单村试算与真实引擎逐日对照，包含在途、早到、溢出和不足',()=>{
  let seed=840137;
  function pick(n){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed%n;}
  let checked=0;
  for(let rep=0;rep<800;rep++){
    const g=pick(4),l={water:5,cap:7,cistern:[0,0,0,0],spring:[],needs:[]};
    l.cistern[g]=pick(6);
    for(let i=0;i<8;i++){
      l.spring.push(pick(5));
      const row=[0,0,0,0];row[g]=Math.floor(pick(9)/3);
      l.needs.push(row);
    }
    let s=start(l);
    for(let i=0;i<2&&!s.outcome;i++){
      const max=Math.min(s.water,3),n=max?pick(max+1):0;
      s=step(s,l,n?g:-1,n);assert.equal(audit(s),0);
    }
    if(s.outcome) continue;
    const n=pick(Math.min(s.water,3)+1),rows=outlook(s,l,g,n);
    for(const [i,row] of rows.entries()){
      const before=s;s=step(s,l,i===0&&n?g:-1,i===0?n:0);
      const consumed=s.used-before.used;
      assert.equal(consumed,Math.min(row.demand,row.available));
      assert.equal(audit(s),0);checked++;
      if(s.outcome){assert.equal(row.lack,s.missing[g]);break;}
    }
  }
  assert.ok(checked>500);console.log('核对预测与实际结算',checked,'村日');
});
