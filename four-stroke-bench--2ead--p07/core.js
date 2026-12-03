"use strict";
const Bench = (() => {
  const strokes = ["仰泳", "蛙泳", "蝶泳", "自由泳"];
  const full = 15;
  function cmp(a,b) { return a < b ? -1 : a > b ? 1 : 0; }
  function ordered(people) { return [...people].sort((a,b) => cmp(a.id,b.id)); }
  function sequence(a,b) {
    for (let i=0; i<a.length; i++) {
      const first=a[i]?.id, second=b[i]?.id;
      if (first===second) continue;
      if (first==null) return 1;
      if (second==null) return -1;
      return cmp(first,second);
    }
    return 0;
  }
  // Mask bits are occupied strokes. A swimmer enters once per DP layer.
  function assign(people) {
    let dp=Array(16).fill(null);
    dp[0]={sum:0,count:1,legs:Array(4).fill(null)};
    for (const p of ordered(people)) {
      const next=dp.slice();
      for (let mask=0; mask<16; mask++) {
        const prev=dp[mask];
        if (!prev) continue;
        for (let leg=0; leg<4; leg++) {
          if (mask & (1<<leg) || p.times[leg]==null) continue;
          const target=mask | (1<<leg), sum=prev.sum+p.times[leg], old=next[target];
          if (old && old.sum<sum) continue;
          const legs=prev.legs.slice(); legs[leg]=p;
          if (!old || old.sum>sum) next[target]={sum,count:prev.count,legs};
          else next[target]={sum,count:prev.count+old.count,legs:sequence(legs,old.legs)<0?legs:old.legs};
        }
      }
      dp=next;
    }
    if (dp[full]) return {...dp[full],complete:true};
    const partial=dp.filter(Boolean).sort((a,b)=>
      b.legs.filter(Boolean).length-a.legs.filter(Boolean).length ||
      a.sum-b.sum || sequence(a.legs,b.legs))[0];
    return {...partial,complete:false,count:0};
  }
  // Count cheapest distinct completions after a fixed prefix. Only unfilled
  // strokes enter this DP, so entire lexicographic branches can be skipped.
  function completions(people, depth, used) {
    const n=1<<(4-depth), costs=Array(n).fill(Infinity), counts=Array(n).fill(0);
    costs[0]=0; counts[0]=1;
    for (const p of people) {
      if (used.has(p.id)) continue;
      // Descending masks ensure every update uses a state from before p.
      for (let mask=n-2;mask>=0;mask--) {
        if (!counts[mask]) continue;
        for (let leg=depth;leg<4;leg++) {
          const bit=1<<(leg-depth), time=p.times[leg];
          if (mask&bit || time===null) continue;
          const dst=mask|bit, cost=costs[mask]+time;
          if (cost<costs[dst]) {costs[dst]=cost;counts[dst]=counts[mask];}
          else if (cost===costs[dst]) counts[dst]+=counts[mask];
        }
      }
    }
    return {cost:costs[n-1],count:counts[n-1]};
  }
  const pageSize=4;
  function fastestPage(people, main, offset=0) {
    if (!Number.isSafeInteger(offset) || offset<0) throw Error("首发序号无效。");
    const rows=[], all=ordered(people), used=new Set(), prefix=[];
    let skip=offset;
    function visit(sum) {
      const depth=prefix.length;
      if (depth===4) {rows.push(prefix.map(p=>p.id));return;}
      for (const p of all) {
        if (rows.length===pageSize) return;
        if (p.times[depth]==null || used.has(p.id)) continue;
        const nextSum=sum+p.times[depth];
        if (nextSum>main.sum) continue;
        used.add(p.id);
        const rest=completions(all,depth+1,used);
        if (nextSum+rest.cost===main.sum) {
          if (skip>=rest.count) skip-=rest.count;
          else {prefix.push(p);visit(nextSum);prefix.pop();}
        }
        used.delete(p.id);
      }
    }
    if (main.complete && offset<main.count) visit(0);
    return rows;
  }
  function fastestRank(people,main,ids) {
    const all=ordered(people), used=new Set();
    let ahead=0,sum=0;
    for(let leg=0;leg<4;leg++) {
      const chosen=all.find(p=>p.id===ids[leg]);
      if (!chosen || used.has(chosen.id) || chosen.times[leg]==null) throw Error("首发序列无效。");
      for(const p of all) {
        if (p.id>=chosen.id) break;
        if (p.times[leg]==null || used.has(p.id)) continue;
        used.add(p.id);
        const rest=completions(all,leg+1,used);
        if(sum+p.times[leg]+rest.cost===main.sum) ahead+=rest.count;
        used.delete(p.id);
      }
      used.add(chosen.id);sum+=chosen.times[leg];
    }
    if (!main.complete || sum!==main.sum || ids.length!==4) throw Error("仅能定位最快首发。");
    return ahead;
  }
  function scoreCompare(a,b) {
    return b.coverage-a.coverage || a.worst-b.worst || a.total-b.total;
  }
  function evaluate(main,bench) {
    const cards=main.legs.map(absent => {
      const pool=main.legs.filter(p=>p!==absent).concat(bench);
      const lineup=assign(pool);
      return {...lineup,absent,delta:lineup.complete?lineup.sum-main.sum:null};
    });
    const deltas=cards.flatMap(c=>c.complete?[c.delta]:[]);
    return {bench,cards,coverage:deltas.length,worst:deltas.length?Math.max(...deltas):null,
            total:deltas.reduce((a,b)=>a+b,0)};
  }
  function plan(people,limit=1,chosen=null) {
    if (!Number.isInteger(limit)||limit<0||limit>2) throw Error("候补上限应为 0、1 或 2。");
    const all=ordered(people);
    let main=assign(all);
    if (!main.complete) return {main,options:[],winner:null};
    if (chosen) {
      const legs=chosen.map(id=>all.find(p=>p.id===id));
      if (legs.length!==4 || new Set(legs).size!==4 ||
          legs.some((p,i)=>!p || p.times[i]==null) ||
          legs.reduce((sum,p,i)=>sum+p.times[i],0)!==main.sum)
        throw Error("请在四棒各选一名不同队员，并使总成绩等于最快参考时间。");
      main={...main,legs};
    }
    return reservePlan(all,main,limit,2);
  }
  function reservePlan(all,main,limit,maxSize) {
    const rest=all.filter(p=>!main.legs.includes(p)), options=[null,null,null];
    function consider(set) {
      const current=evaluate(main,set), k=set.length, old=options[k];
      if (!old || scoreCompare(current,old)<0) options[k]={...current,ties:1};
      else if (scoreCompare(current,old)===0) old.ties++;
    }
    consider([]);
    for (let i=0;maxSize>=1 && i<rest.length;i++) {
      consider([rest[i]]);
      for (let j=i+1;maxSize>=2 && j<rest.length;j++) consider([rest[i],rest[j]]);
    }
    let winner=null, equal=0;
    for (const o of options.slice(0,limit+1).filter(Boolean)) {
      if (!winner || scoreCompare(o,winner)<0) {winner=o;equal=o.ties;}
      else if (!scoreCompare(o,winner)) equal+=o.ties;
    }
    return {main,options,winner:{...winner,allTies:equal}};
  }
  // Each row uses exactly the eligible pool and declared cap. The page is
  // bounded; candidates from earlier/later pages do not enter this calculation.
  function comparePage(people,main,limit,offset) {
    const all=ordered(people), lookup=new Map(all.map(p=>[p.id,p]));
    return fastestPage(all,main,offset).map(ids=>{
      const legs=ids.map(id=>lookup.get(id));
      const {winner}=reservePlan(all,{...main,legs},limit,limit);
      return {ids,legs,bench:winner.bench,coverage:winner.coverage,worst:winner.worst,
              total:winner.total,losses:winner.cards.map(c=>c.delta)};
    });
  }
  return {strokes,assign,plan,cmp,fastestPage,fastestRank,comparePage,pageSize};
})();
if (typeof module!=="undefined") module.exports=Bench;
