/* Two synthetic seas differ strictly inside an acquisition gap. */
(function(root) {
  'use strict'
  const M=typeof module==='object'?require('./model'):root.Tide
  function evaluate(amplitude=.35) {
    if (!Number.isFinite(amplitude)||amplitude<0||amplitude>.5) throw new RangeError('脉冲幅值范围为 0 到 0.50 m')
    const p={...M.defaults,b:.18,cadence:45,gap:120,seed:13,anomaly:false}
    const base=M.run(p), center=3*M.T
    const pulse=t=>{
      const x=(t-center-100)/42
      return Math.abs(x)>=1?0:amplitude*Math.exp(1-1/(1-x*x))
    }
    const waterA=t=>M.sea(t,p), waterB=t=>waterA(t)+pulse(t)
    const rowsA=base.rows, rowsB=rowsA.map(r=>({t:r.t,h:r.h+pulse(r.t)}))
    const fitA=M.fit(rowsA,2), fitB=M.fit(rowsB,2)
    const extrema=fn=>M.turns(M.dense(fn,center-M.T/4,center+M.T/4,.1),true)
    const actualA=extrema(waterA),actualB=extrema(waterB)
    const fittedA=extrema(fitA),fittedB=extrema(fitB)
    const sampleDifference=Math.max(...rowsA.map((r,i)=>Math.abs(r.h-rowsB[i].h)))
    const predictionDifference=Math.max(...M.dense(t=>Math.abs(fitA(t)-fitB(t)),center-M.T/4,center+M.T/4,.25).map(r=>r.h))
    const events=e=>e.map(v=>({minutesFromCenter:v.t-center,heightM:v.h,kind:v.kind}))
    const results={amplitudeM:amplitude,measurementCount:rowsA.length,sampleDifferenceM:sampleDifference,
      predictionDifferenceM:predictionDifference,pulseSupportMin:[58,142],gapMin:[25,145],
      aDouble:M.hasDouble(actualA,3),bDouble:M.hasDouble(actualB,3),
      fitADouble:M.hasDouble(fittedA,3),fitBDouble:M.hasDouble(fittedB,3),
      extremaA:events(actualA),extremaB:events(actualB)}
    return {results,rowsA,rowsB,waterA,waterB,fitA}
  }
  if(typeof module==='object') module.exports=evaluate
  else root.TidePair=evaluate
})(typeof globalThis!=='undefined'?globalThis:this)
