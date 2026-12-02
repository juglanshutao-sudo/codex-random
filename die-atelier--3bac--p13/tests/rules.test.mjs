import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {start,plan,act,decode,encode,current,seals,tally,chance,forecast,FACES,REFITS} from '../game.mjs';
import {run} from './strategies.mjs';
import {visibleSides} from '../art.mjs';

test('fixed seed has concrete manifest and casts; other seeds and socket identities matter',()=>{
  const orders=plan('GILD-24');
  assert.deepEqual(orders.map(o=>[o.name,o.b,o.g]),[['Tideglass',1,2],['Pocket heliostat',3,1],['Meridian compass',1,3],['Transit sextant',2,3],['Survey lens',1,4]]);
  assert.deepEqual(orders[0].casts,[[4,3],[5,0],[0,4],[4,0]]);
  assert.notDeepEqual(plan('gild-24'),orders);
  assert.equal(new Set(orders.map(o=>o.name)).size,5);
  for(const seed of ['',null,' ','a\n','x'.repeat(41),'<tag>'])assert.throws(()=>start(seed));
  assert.doesNotThrow(()=>start('x'.repeat(40)));
});

function allMelt(s){
  while(s.phase==='ready') s=act(act(s,['roll']),['melt']);
  return s;
}
test('full failure path, all shims, a durable refit, insufficient funds and terminal rejection',()=>{
  let s=start('GILD-24'), first=s;
  s=allMelt(s);assert.equal(s.shims,6);assert.equal(s.phase,'shop');assert.equal(s.book[0].done,false);
  for(const e of [['fit',6,'p'],['fit',-1,'p'],['fit',0,'null'],['fit',0.5,'p'],['hold',false],['roll']])assert.throws(()=>act(s,e));
  assert.throws(()=>act({...s,shims:1},['fit',0,'p']));
  s=act(s,['fit',0,'p']);assert.equal(s.shims,4);assert.equal(s.faces[0],'p');assert.equal(first.faces[0],'b');
  for(let i=1;i<5;i++){
    s=allMelt(s);
    if(i!==4)s=act(s,['hold']);
    assert.equal(s.faces[0],'p');
  }
  assert.equal(s.phase,'end');assert.equal(s.events.length,44);assert.equal(tally(s),20);assert.equal(seals(s),0);
  assert.throws(()=>act(s,['roll']));assert.deepEqual(decode(encode(s)),s);
});
test('malformed imports, illegal phases, oversize files and injected decisions',()=>{
  for(const text of ['{','null','[]','{}',' '.repeat(16001),JSON.stringify({seed:'A',events:[['roll']],version:2}),
    JSON.stringify({seed:'A',version:1,events:Array(45).fill(['roll'])})])assert.throws(()=>decode(text));
  const s=act(start('GILD-24'),['roll']);
  for(const e of [['roll'],['give',-1,'g'],['give',0,'g'],['give',false,'b'],['give',0,'b',1],['give',0,'__proto__'],null,{},['hold']]){
    assert.throws(()=>decode(JSON.stringify({version:1,seed:s.seed,events:s.events.concat([e])})));
  }
  assert.equal(s.events.length,1);
});
test('conditional forecast on known roll; twin material clips to remaining requirement; prism routes one unit',()=>{
  let s=act(start('GILD-24'),['roll']);assert.deepEqual(s.pair,[4,3]);
  s={...s,faces:['b','g','b','g','bb','g'],given:{b:0,g:2}};
  assert.equal(forecast(s),1);
  const settled=act(s,['give',0,'b']);
  assert.equal(settled.given.b,1);assert.equal(settled.book[0].done,true);assert.equal(settled.shims,3);
  const prism={...s,faces:['b','g','b','g','p','g'],given:{b:0,g:0}};
  assert.deepEqual(act(prism,['give',0,'b']).given,{b:1,g:0});
  assert.deepEqual(act(prism,['give',0,'g']).given,{b:0,g:1});
});
// Enumerate all 1,296 ordered two-pair histories. Choose the first delivery by
// counting successes over unknown second pairs before taking the maximum.
function enumerateTwo(faces,b,g){
  const outcomes=[];
  const yieldOf={b:[[1,0]],g:[[0,1]],bb:[[2,0]],gg:[[0,2]],p:[[1,0],[0,1]]};
  for(const a of faces)for(const z of faces)outcomes.push([[0,0],...yieldOf[a],...yieldOf[z]]);
  let winning=0;
  for(const first of outcomes){
    let best=0;
    for(const [x,y] of first){
      let count=0;
      for(const second of outcomes)if(second.some(([u,v])=>x+u>=b&&y+v>=g))count++;
      best=Math.max(best,count);
    }
    winning+=best;
  }
  return winning/1296;
}
test('independent 1,296-history enumerator agrees for five die builds and 25 requirement pairs',()=>{
  const basic=start('GILD-24').faces;
  for(const faces of [basic,['p','bb','bb','gg','b','g'],Array(6).fill('p'),Array(6).fill('bb'),['p','p','gg','g','g','g']]){
    for(let b=0;b<=4;b++)for(let g=0;g<=4;g++)
      assert.ok(Math.abs(chance(faces,b,g,2)-enumerateTwo(faces,b,g))<1e-12);
  }
  assert.equal(chance(basic,0,0,0),1);assert.equal(chance(basic,1,0,0),0);
  assert.equal(chance(basic,2,3,4),0);assert.equal(chance(basic,1,0,1),.75);
});
test('fixed-die long-horizon preview exposes a reversal for two successive orders',()=>{
  const s=start('GILD-24'),f=s.faces.slice();f[1]='bb';
  const [a,b]=s.orders.slice(1);
  assert.ok(chance(f,a.b,a.g,4)>chance(s.faces,a.b,a.g,4));
  assert.ok(chance(f,b.b,b.g,4)<chance(s.faces,b.b,b.g,4));
});
test('every prefix resumes the same winning run and exact future state',()=>{
  const example=readFileSync(new URL('../examples/north-17.json',import.meta.url),'utf8');
  const s=decode(example);
  assert.equal(s.phase,'end');assert.equal(s.events.length,44);assert.equal(seals(s),4);assert.equal(tally(s),34);
  for(let i=0;i<=s.events.length;i++){
    let prefix=decode(JSON.stringify({seed:s.seed,version:1,events:s.events.slice(0,i)}));
    assert.deepEqual(s.events.slice(i).reduce(act,prefix),s);
  }
});
test('strategies can win with different permanent faces across matched seeds',()=>{
  const styles=['stock',...REFITS,'adapt'],totals=[0,0,0,0,0];
  for(let i=0;i<256;i++){
    styles.forEach((style,k)=>{
      const s=run('PANEL-'+i,style);
      assert.ok(s.shims>=0);assert.equal(s.book.length,5);assert.deepEqual(decode(encode(s)),s);
      totals[k]+=Number(seals(s)>=3);
    });
  }
  assert.deepEqual(totals,[91,202,217,168,232]);
});

test('all six rendered corners are rigid rotations of one physical numbered cube',()=>{
  // The first three outward normals form the reference ordered corner (F1,F2,F3).
  // Opposites use the convention F1/F6, F2/F5 and F3/F4.
  const normals=[[0,0,1],[1,0,0],[0,1,0],[0,-1,0],[-1,0,0],[0,0,-1]];
  const dot=(u,v)=>u.reduce((sum,x,i)=>sum+x*v[i],0);
  const cross=(u,v)=>[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
  for(const [top,[l,r]] of visibleSides.entries()){
    const [t,a,b]=[top,l,r].map(i=>normals[i]);
    assert.equal(dot(t,a),0);assert.equal(dot(a,b),0);assert.equal(dot(t,b),0);
    assert.equal(dot(cross(t,a),b),1,'F'+(top+1)+' corner must preserve handedness');
  }
});
