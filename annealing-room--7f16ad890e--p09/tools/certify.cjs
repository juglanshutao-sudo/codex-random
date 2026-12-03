const E=require("../engine.js"), levels=require("../levels.js"), assert=require("node:assert/strict");
function certify(l,index){
  const terminals={won:0,hot:0,cracked:0}, first={}, wins=[];
  function visit(s,path){
    if(s.status!=="playing"){
      terminals[s.status]++;
      first[s.status]??={path,state:s};
      if(s.status==="won") wins.push(path.join(""));
      assert.deepEqual(E.replay(l,path),s);
      return;
    }
    for(let a=0;a<=(s.left ? 2 : 0);a++){
      const child=E.step(l,s,a);
      assert.equal(child.turn,s.turn+1);
      assert.ok(child.left>=0 && child.s.every(x=>x>=0));
      assert.ok(child.t.reduce((a,b)=>a+b,0)<=s.t.reduce((a,b)=>a+b,0));
      if(a)assert.equal(Math.abs(child.flux[a-1]),0);
      visit(child,[...path,a]);
    }
  }
  visit(E.initial(l),[]);
  for(const k of Object.keys(terminals))assert.ok(terminals[k]>0);
  assert.ok(wins.every(p=>p.includes("1")&&p.includes("2")));
  return {order:index+1,terminals,first,wins};
}
console.log(JSON.stringify(levels.map(certify),null,2));
