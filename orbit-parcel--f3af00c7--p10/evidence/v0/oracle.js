// Deliberately exhaustive: enumerate all K^N label strings, then inspect each region.
function oracle(p) {
  const n = p.w * p.h, k = p.cores.length, ways = [];
  for (let mask = 0; mask < k ** n; mask++) {
    let rest = mask;
    const a = Array.from({length:n}, () => { const v = rest % k; rest = Math.floor(rest/k); return v; });
    const ok = p.cores.every(([cx,cy], s) => {
      const members = a.map((v,i)=> v===s ? i : -1).filter(i=>i!==-1);
      if (!members.length) return false;
      for(let i=0;i<n;i++){
        const x=i%p.w,y=Math.floor(i/p.w);
        if(Math.abs(2*x-cx)<=1 && Math.abs(2*y-cy)<=1 && a[i]!==s) return false;
        if(a[i]===s && !members.some(j=>x+j%p.w===cx && y+Math.floor(j/p.w)===cy)) return false;
      }
      const reached=new Set(members.slice(0,1));
      for(const i of reached) for(const j of members)
        if(Math.abs(i%p.w-j%p.w)+Math.abs(Math.floor(i/p.w)-Math.floor(j/p.w))===1) reached.add(j);
      return reached.size===members.length;
    });
    if(ok) ways.push(a);
  }
  return ways;
}
module.exports=oracle;
if(require.main===module){
  for (const p of [{w:3,h:2,cores:[[0,1],[3,1]]},{w:2,h:2,cores:[[0,0],[2,2]]}])
    console.log(JSON.stringify({p,solutions:oracle(p)}));
}
