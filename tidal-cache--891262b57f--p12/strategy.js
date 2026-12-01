/* A public-information decision tree. No hidden site or seed is accepted. */
const TideStrategy = (() => {
  function investigate(rows, candidates, observations, budget, selected) {
    const plausible=candidates.filter(site=>observations.every(({q,answer})=>rows[q][site]===answer));
    if (!plausible.length) throw Error("回报之间存在矛盾");
    function groups(sites,q) {
      const split=new Map();
      for (const site of sites) {
        const answer=rows[q][site];
        if (!split.has(answer)) split.set(answer,[]);
        split.get(answer).push(site);
      }
      return split;
    }
    const memo=new Map();
    function shortest(sites) {
      if (sites.length<=1) return 0;
      const key=sites.join(",");
      if (memo.has(key)) return memo.get(key);
      let best=Infinity;
      for (let q=0;q<rows.length;q++) {
        const split=groups(sites,q);
        if (split.size===1) continue;
        const worst=Math.max(...Array.from(split.values(),shortest));
        best=Math.min(best,1+worst);
      }
      memo.set(key,best);
      return best;
    }
    function option(q) {
      const branches=Array.from(groups(plausible,q),([answer,sites])=>({
        answer,count:sites.length,extra:shortest(sites)
      })).sort((a,b)=>a.answer-b.answer);
      return {q,branches,cost:1+Math.max(...branches.map(b=>b.extra))};
    }
    const depth=shortest(plausible), remaining=budget-observations.length;
    const chosen=option(selected);
    let best=null;
    if (Number.isFinite(depth) && depth>0) {
      for (let q=0;q<rows.length;q++) {
        const candidate=option(q);
        if (candidate.cost===depth) {best=candidate;break;}
      }
    }
    return {count:plausible.length,depth,remaining,chosen,best};
  }
  return {investigate};
})();
if (typeof module!=="undefined") module.exports=TideStrategy;
