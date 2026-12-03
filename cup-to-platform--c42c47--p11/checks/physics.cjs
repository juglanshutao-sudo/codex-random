const assert=require('node:assert/strict');
const E=require('../engine.js'),routes=require('../examples/routes.js');
const decode=s=>Array.from(s,x=>({'+':1,'.':0,'-':-1})[x]);
const results=[];
for(const [i,l] of E.levels.entries()){
  const flat=E.replay(l,Array(l.beats).fill(0));
  assert(flat.every(s=>s.x===0&&s.amp===0&&s.fill===l.fill));
  for(const [kind,code] of Object.entries(routes[i])){
    const seq=decode(code),tr=E.replay(l,seq),mir=E.replay(l,seq.map(x=>-x));
    const end=tr.at(-1),park=tr[l.beats*E.BEAT],j=E.judge(l,end);
    assert.equal(j.win,kind==='pass');assert(j.checks.position&&j.checks.speed);
    assert(!E.judge(l,park).win);
    for(let k=1;k<tr.length;k++){assert(tr[k].fill<=tr[k-1].fill);assert(Math.abs(tr[k].slope+mir[k].slope)<1e-12);assert(Math.abs(tr[k].x+mir[k].x)<1e-12);}
    for(const chunk of [1,7,17,31]) {
      let s=E.initial(l);
      while(s.tick<tr.length-1)for(let n=0;n<chunk&&s.tick<tr.length-1;n++)s=E.advance(l,seq,s);
      assert.deepEqual(s,end);
    }
    results.push({level:i+1,kind,code,stop:park,settled:end,result:j});
  }
}
console.log(JSON.stringify({version:'V0',hz:E.HZ,rows:results},null,2));
