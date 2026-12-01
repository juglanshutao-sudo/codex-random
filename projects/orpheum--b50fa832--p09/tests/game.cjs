const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const G=require('../engine.js');
function perfect(seed) {
  const bad=new Set();
  function search(s) {
    if(s.end) return s;
    const key=[s.i,...Object.values(s.board),s.spent].join(',');
    if(bad.has(key)) return null;
    const q=s.sheet[s.i].q;
    const orders=[[],['al'],['ar'],['book'],['role']];
    const sets=[[],['cl'],['cr'],['l0'],['l1'],['l2']];
    const pairs=orders.flatMap(a=>sets.map(b=>[...a,...b]));
    const tryPlan=(tmp,allowExtra)=>{
      for(const moves of pairs){
        let t=tmp;
        for(const m of moves){if(G.denied(t,m)){t=null;break;}t=G.step(t,m);}
        if(!t)continue;
        if(G.items(q,t.board).every(x=>x.ok)){
          const win=search(G.step(t,'go'));
          if(win)return win;
        }
        if(allowExtra&&moves.length&&!G.denied(t,'extra')){
          const win=tryPlan(G.step(t,'extra'),false);if(win)return win;
        }
      }
      return null;
    };
    const win=tryPlan(s,false)||tryPlan(s,true);
    if(!win)bad.add(key);
    return win;
  }
  return search(G.start(seed));
}
const routes=[];
for(let seed=1;seed<=6;seed++){
  const win=perfect(seed);
  assert.ok(win);assert.equal(win.good,18);assert.equal(win.found,3);assert.equal(win.end,'win');
  assert.deepEqual(G.restore(G.pack(win)),win);
  let loss=G.start(seed);while(!loss.end)loss=G.step(loss,'go');
  assert.equal(loss.end,'loss');assert.equal(loss.i,12);
  routes.push(G.pack(win));
  console.log('seed',seed,G.variants[(seed-1)%3],'perfect',win.good,'of 18; reveals',win.found,'/3; idle closes at beat',loss.i,'; extensions',win.actions.filter(x=>x==='extra').length);
}
const distinct=new Set(routes.map(x=>x.actions.join('/')));
assert.equal(distinct.size,6);
let s=G.start();
s=G.step(s,'cr');assert.match(G.denied(s,'ar'),/路段/);
s=G.step(s,'book');assert.match(G.denied(s,'role'),/已行动/);
s=G.step(s,'extra');assert.equal(G.denied(s,'ar'),'');assert.match(G.denied(s,'extra'),/已用/);
s=G.step(s,'go');assert.ok(s.log[0].line.includes('火柴盒'));s=G.step(s,'go');assert.ok(s.log[1].line.includes('盐还'));
assert.throws(()=>G.restore({version:1,seed:1,actions:['cl']}));assert.throws(()=>G.restore({version:1,seed:1,actions:['__proto__']}));
for(const value of [0,7,'1',NaN,1.5])assert.throws(()=>G.start(value));
for(const value of [null,{},[],{version:1,seed:1,actions:Array(110).fill('go')}])assert.throws(()=>G.restore(value));
assert.throws(()=>G.step(G.restore(routes[0]),'go'));
// Isolating improvisation changes the text even on an otherwise identical perfect opening.
const a=G.step(G.step(G.start(),'book'),'go'), b=G.step(G.step(G.step(G.start(),'book'),'extra'),'go');
assert.equal(a.good,b.good);assert.notEqual(a.log[0].line,b.log[0].line);
console.log('PASS: six different winning action streams; blocked road; crew exclusivity; act limit; altered dialogue; strict input checking; immutable reconstruction.');
if(process.argv.includes('--write-routes')){
  fs.writeFileSync(path.join(__dirname,'../evidence/winning-scores.json'),JSON.stringify(routes,null,2)+'\n');
}
