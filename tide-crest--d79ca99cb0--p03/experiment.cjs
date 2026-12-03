const fs=require('node:fs'), path=require('node:path')
const M=require('./model')
const out=process.argv[2]||path.join(__dirname,'evidence')
fs.mkdirSync(out,{recursive:true})
const csv=[['b','cadence_min','gap_min','noise_m','seed','anomaly','method','truth_n','pred_n','hit_n','miss','extra','wrong_cycles_of_3','abs_time_sum_min','height_bias_sum_m','abs_height_sum_m','gap_truth','gap_truth_matched','gap_both_inside','gap_pred','common_high_count','common_high_abs_min']]
const sum=(arr)=>arr.reduce((a,b)=>a+b,0)
const tally={}
for (const b of [.18,.26,.32,.40]) for (const cadence of [15,45,75]) for (const gap of [0,120]) for (const seed of [2,7,13,29]) for (const anomaly of [false,true]) {
  const r=M.run({b,cadence,gap,seed,anomaly})
  const common = new Set(r.methods.quadratic.score.pairs.filter(q=>q.truth.kind==='high' && r.methods.m4.score.pairs.some(d=>d.truth===q.truth)).map(q=>q.truth))
  for (const id of M.METHODS) {
    const result=r.methods[id], s=result.score, shared=s.pairs.filter(q=>common.has(q.truth))
    const time=sum(s.pairs.map(q=>Math.abs(q.pred.t-q.truth.t))), bias=sum(s.pairs.map(q=>q.pred.h-q.truth.h))
    const dh=sum(s.pairs.map(q=>Math.abs(q.pred.h-q.truth.h)))
    const tcommon=sum(shared.map(q=>Math.abs(q.pred.t-q.truth.t)))
    csv.push([b,cadence,gap,r.p.noise,seed,Number(anomaly),id,r.actual.length,result.events.length,s.pairs.length,s.miss,s.extra,s.wrong,time,bias,dh,s.gapTruth,s.gapTruthMatched,s.gapBothInside,s.gapPred,shared.length,tcommon])
    const group=anomaly?'off_model':b>=.32?'stable_double':'single_or_subthreshold'
    const agg=tally[group]??={}
    const a=agg[id]??={cases:0,wrong:0,hits:0,miss:0,extra:0,time:0,bias:0,absHeight:0,common:0,tcommon:0,gapTruth:0,gapTruthMatched:0,gapBothInside:0,gapPred:0}
    for (const [k,v] of Object.entries({cases:1,wrong:s.wrong,hits:s.pairs.length,miss:s.miss,extra:s.extra,time,bias,absHeight:dh,common:shared.length,tcommon,gapTruth:s.gapTruth,gapTruthMatched:s.gapTruthMatched,gapBothInside:s.gapBothInside,gapPred:s.gapPred})) a[k]+=v
  }
}
fs.writeFileSync(path.join(out,'trials.csv'),csv.map(r=>r.join(',')).join('\n')+'\n')
const normalized={}
for (const [group,values] of Object.entries(tally)) {
  normalized[group]={}
  for (const [id,a] of Object.entries(values)) normalized[group][id]={
    cases:a.cases,cycles:a.cases*3,wrongCycles:a.wrong,miss:a.miss,extra:a.extra,
    hits:a.hits,commonHighN:a.common,commonHighMAE:a.common ? a.tcommon/a.common:null,
    timeMAE:a.time/a.hits, heightBiasM:a.bias/a.hits,heightMAEM:a.absHeight/a.hits,
    gapTruth:a.gapTruth, gapTruthMatched:a.gapTruthMatched,gapBothInside:a.gapBothInside,gapPred:a.gapPred
  }
}
const d=normalized.stable_double, h=d.m4, q=d.quadratic
const improvementPoints=100*(q.wrongCycles-h.wrongCycles)/q.cycles
const timingReduction=1-h.commonHighMAE/q.commonHighMAE
const summary={cases:(csv.length-1)/4,metrics:normalized,primary:{improvementPoints,timingReduction,pass:improvementPoints>=20 && timingReduction>=.2}}
fs.writeFileSync(path.join(out,'summary.json'),JSON.stringify(summary,null,2)+'\n')
console.log(JSON.stringify(summary.primary))
