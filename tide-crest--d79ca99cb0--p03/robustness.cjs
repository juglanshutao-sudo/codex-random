const fs=require('node:fs'),path=require('node:path')
const M=require('./model'),pair=require('./paired')
const out=process.argv[2]||path.join(__dirname,'evidence')
fs.mkdirSync(out,{recursive:true})
const groups=[[2,7,13,29],[101,102,103,104],[501,502,503,504],Array.from({length:40},(_,i)=>i+1001)]
const groupsResults=[]
const perSeed=[['seed','n_cycles','quadratic_wrong','m4_wrong','common_high','quadratic_abs_min','m4_abs_min']]
for(const seeds of groups) {
  let n=0, qWrong=0, mWrong=0, common=0, qTime=0, mTime=0
  for(const seed of seeds) {
    let q=0,m=0,hits=0,qt=0,mt=0
    for(const b of [.32,.40]) for(const cadence of [15,45,75]) for(const gap of [0,120]) {
      const r=M.run({seed,b,cadence,gap})
      const qScore=r.methods.quadratic.score, mScore=r.methods.m4.score
      q+=qScore.wrong;m+=mScore.wrong
      const matches=new Map(mScore.pairs.map(p=>[p.truth,p.pred]))
      for(const p of qScore.pairs.filter(x=>x.truth.kind==='high' && matches.has(x.truth))){
        hits++
        qt+=Math.abs(p.truth.t-p.pred.t)
        mt+=Math.abs(p.truth.t-matches.get(p.truth).t)
      }
    }
    perSeed.push([seed,36,q,m,hits,qt,mt])
    n+=36;qWrong+=q;mWrong+=m;common+=hits;qTime+=qt;mTime+=mt
  }
  const pp=100*(qWrong-mWrong)/n, reduction=1-mTime/qTime
  groupsResults.push({seeds,cycles:n,qWrong,mWrong,common,errorReductionPP:pp,timingReduction:reduction,
    passBoth:pp>=20 && reduction>=.2})
}
let center=0,sides=0
for(const b of [.18,.26,.32,.40])for(const cadence of [15,45,75])for(const gap of [0,120])for(const seed of groups[0]){
  const r=M.run({b,cadence,gap,seed,anomaly:true})
  for(const k of [2,3,4]) if(M.hasDouble(r.actual,k)!==M.hasDouble(r.methods.m4.events,k)) {
    if(k===3)center++;else sides++
  }
}
const summary={groups:groupsResults,offModelCycleErrors:{center,centerCycles:96,sides,sideCycles:192},paired:pair().results}
fs.writeFileSync(path.join(out,'robustness.json'),JSON.stringify(summary,null,2)+'\n')
fs.writeFileSync(path.join(out,'seed-sensitivity.csv'),perSeed.map(r=>r.join(',')).join('\n')+'\n')
console.log(JSON.stringify(summary,null,2))
