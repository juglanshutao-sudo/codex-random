const fs=require('fs'), assert=require('node:assert/strict'), G=require('./engine.js');
function choices(s){
  if(s.phase==='pick'){
    const seen=new Set();return G.routes(s.dice,s.pos).flat().map((v,i)=>{
      const key=[v.r,v.steps].join();if(!v.legal||seen.has(key))return null;seen.add(key);return 'pick:'+i;}).filter(Boolean);
  }
  return {press:['roll','bank'],gate:['anchor:0','anchor:1'],camp:['next'],end:[]}[s.phase];
}
function seek(test, seed='024', limit=32){
 const q=[[G.newGame(seed),[]]],visited=new Set();
 for(let i=0;i<q.length;i++){
  const [s,cmds]=q[i];if(test(s,cmds))return cmds;
  const k=[s.day,s.i,s.pos,s.anchor,s.last,s.phase].join('/');
  if(visited.has(k)||s.i>limit)continue;visited.add(k);
  for(const c of choices(s))q.push([G.act(s,c),[...cmds,c]]);
 }
 throw Error('fixture unreachable');
}
function fixture(name, commands){
 let s=G.newGame();const steps=[s];for(const c of commands){s=G.act(s,c);steps.push(s);}
 assert.deepEqual(s,G.replay('024',commands));fs.writeFileSync('examples/'+name+'.json',JSON.stringify({seed:'024',commands,steps},null,2)+'\n');
 console.log(name, commands.length, s.phase,s.result,s.day,s.pos, s.trace);
}
const gate=['pick:1','roll','pick:0','roll','pick:0'];
fixture('anchor-ridge',[...gate,'anchor:0','roll']);
fixture('anchor-stream',[...gate,'anchor:1','roll']);
fixture('camp-early',[...gate,'anchor:1','bank']);
const cascade=seek(s=>s.trace.length>=2 && s.trace[1].from>s.trace[1].to);
fixture('cascade',cascade);
const prevented=cascade.map(c=>c==='anchor:0'?'anchor:1':c);
fixture('cascade-prevented',prevented);
assert.deepEqual(G.replay('024',cascade).pos,[0,2]);
assert.deepEqual(G.replay('024',prevented).pos,[2,3]);
fixture('win',seek(s=>s.result==='win'));
fixture('loss',seek(s=>s.result==='loss'));
let linked=0, boards=0;
for(let a=0;a<=9;a++)for(let b=0;b<=9;b++)for(let aa=0;aa<=a;aa++)for(let ab=0;ab<=b;ab++)for(let r=0;r<2;r++){
 const t=G.slide([a,b],[aa,ab],r);assert.ok(t.end[0]>=aa&&t.end[1]>=ab);
 assert.ok(t.end[0]<=a&&t.end[1]<=b&&t.trace.length<=3);
 if(t.trace.length>1)linked++;boards++;
}
console.log('checked',boards,'slide states including',linked,'linked slides');
