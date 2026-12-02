// Search the best possible delivery count and enumerate viable opening choices.
const g=require("../oven.js");
function solve(s, memo=new Map()){
  if(g.ended(s)) return {count:g.score(s),actions:[]};
  const k=JSON.stringify(s);
  if(memo.has(k)) return memo.get(k);
  let best={count:-1};
  for(const a of g.legal(s).sort((a,b)=>b.startsWith("load")-a.startsWith("load"))){
    const next=solve(g.step(s,a),memo);
    if(next.count>best.count) best={count:next.count,actions:[a,...next.actions]};
    if(best.count===s.jobs.length) break;
  }
  memo.set(k,best);
  return best;
}
if(require.main===module){
  g.shifts.forEach((sh,id)=>{
    const s=g.start(id), win=solve(s), open=g.legal(s).filter(a=>solve(g.step(s,a)).count===sh.orders.length);
    const missed=Array(sh.length).fill("wait").reduce((s,a)=>g.ended(s)?s:g.step(s,a),s);
    console.log(JSON.stringify({id,name:sh.name,delivered:win.count,orders:sh.orders.length,openingOptions:open,actions:win.actions,allWait:g.score(missed)}));
    if(win.count!==sh.orders.length || g.score(missed)!==0 || (id===0 && open.length<2)) process.exitCode=1;
  });
}
module.exports=solve;
