"use strict";
const fs=require("node:fs");
const M=require("./engine.js");

function analyze(input) {
  const {balances,edges,grant_sites=[],withdrawals}=input;
  if(!Array.isArray(balances)||balances.length<3||balances.length>6||!balances.every(v=>Number.isInteger(v)&&Math.abs(v)<=8))
    throw Error("balances 需要 3 至 6 个介于 -8 与 8 的整数");
  const n=balances.length, vertex=i=>Number.isInteger(i)&&i>=0&&i<n;
  const seen=new Set();
  if(!Array.isArray(edges))throw Error("edges 应为无向边列表");
  for(const edge of edges){
    if(!Array.isArray(edge)||edge.length!==2||!edge.every(vertex)||edge[0]===edge[1])throw Error("边的两个端点应有效且不同");
    const key=[...edge].sort().join("-");
    if(seen.has(key))throw Error("请移除重复边");seen.add(key);
  }
  const graph=M.adjacency(n,edges),reachable=new Set([0]);
  for(const i of reachable) for(const j of graph[i]) reachable.add(j);
  if(reachable.size!==n)throw Error("街区图必须连通");
  if(!Array.isArray(grant_sites)||!grant_sites.every(vertex)||new Set(grant_sites).size!==grant_sites.length)
    throw Error("grant_sites 需要无重复的有效街区编号");
  if(!Number.isInteger(withdrawals)||withdrawals<0||withdrawals>4)throw Error("withdrawals 应为 0 至 4 的整数");
  return (grant_sites.length?grant_sites:[null]).map(grant=>{
    const funded=balances.map((v,i)=>v+Number(i===grant));
    const rows=M.coverage(graph,funded,withdrawals);
    return {grant,funded,withdrawals,covered:rows.filter(r=>r.proof.ok).length,count:rows.length,rows:rows.map(r=>{
      const actions=r.proof.ok?r.route:r.proof.moves;
      let balance=r.start.slice();
      const replay=actions.map(([i,sign])=>{
        balance=M.move(graph,balance,i,sign);
        return {vertex:i,action:sign===1?"borrow":"lend",balance};
      });
      return {take:r.take,start:r.start,can_repay:r.proof.ok,replay,root:0,reduced:r.proof.reduced,potential:r.proof.potential,burn_order:r.proof.order};
    })};
  });
}
if(require.main===module){
  try{
    if(process.argv.length!==3)throw Error("用法：node analyze.cjs 关卡.json");
    console.log(JSON.stringify(analyze(JSON.parse(fs.readFileSync(process.argv[2],"utf8"))),null,2));
  } catch(error){console.error(error.message);process.exitCode=1;}
}
module.exports=analyze;
