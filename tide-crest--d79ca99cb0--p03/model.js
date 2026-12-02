/* The browser and Node benchmark use the same numerical implementation. */
(function (root) {
  'use strict'
  const T = 745.236, W = 2*Math.PI/T
  const METHODS = ['sample', 'quadratic', 'm2', 'm4']
  const names = {sample:'采样点', quadratic:'局部二次', m2:'M₂ 回归', m4:'M₂ + M₄ 回归'}
  const defaults = {b:0.32, cadence:45, gap:120, noise:0.006, seed:13, anomaly:false}
  const HEIGHT = 0.015, SEPARATION = 30, TOL = 50
  function rng(seed) {
    let state = seed >>> 0
    return () => {state = (Math.imul(1664525, state) + 1013904223) >>> 0; return state / 4294967296}
  }
  function sea(t, p) {
    const u = (t-3*T-76)/49
    const surge = p.anomaly ? 0.23*Math.exp(-u*u/2) : 0
    return Math.cos(W*t) - p.b*Math.cos(2*W*t) + surge
  }
  function gapBounds(p) {return [3*T+85-p.gap/2, 3*T+85+p.gap/2]}
  function inGap(t,p) {const [a,b] = gapBounds(p); return t > a && t < b}
  function samples(p) {
    const random = rng(p.seed), rows = []
    for (let i=0; i*p.cadence < 6*T; i++) {
      const t = Math.max(0,(i + (random()-0.5)*0.5)*p.cadence)
      const noise = p.noise * Math.sqrt(-2*Math.log(1-random())) * Math.cos(2*Math.PI*random())
      if (!inGap(t,p)) rows.push({t, h:sea(t,p)+noise})
    }
    return rows
  }
  function vertex(l,c,r) {
    const x = l.t-c.t, z = r.t-c.t
    const a = ((l.h-c.h)/x - (r.h-c.h)/z)/(x-z)
    if (Math.abs(a)<1e-14) return c
    const b = (r.h-c.h)/z-a*z, dx = -b/(2*a)
    if (dx<x || dx>z) return c
    return {t:c.t+dx,h:c.h+dx*(b+a*dx)}
  }
  function turns(rows, refine, boundary) {
    const peaks = []
    for (let i=1; i+1<rows.length; i++) {
      const [l,c,r] = [rows[i-1],rows[i],rows[i+1]]
      if (boundary && l.t<boundary[1] && r.t>boundary[0]) continue
      let kind
      if (l.h<c.h && c.h>=r.h) kind='high'
      else if (l.h>c.h && c.h<=r.h) kind='low'
      else continue
      peaks.push({...refine ? vertex(l,c,r) : c, kind})
    }
    return peaks
  }
  function terms(t,n) {
    const a=[1]
    for (let j=1;j<=n;j++) a.push(Math.cos(j*W*t), Math.sin(j*W*t))
    return a
  }
  // Modified Gram-Schmidt on the sampled design, with a numerical rank check.
  function fit(rows,n) {
    const size=1+2*n
    if (rows.length<size) return null
    const design=rows.map(s=>terms(s.t,n))
    const R=Array.from({length:size},()=>Array(size).fill(0)), Q=[], projected=[]
    for (let j=0;j<size;j++) {
      const v=design.map(row=>row[j])
      for (let k=0;k<j;k++) {
        const dot=v.reduce((s,x,i)=>s+x*Q[k][i],0)
        R[k][j]=dot
        for (let i=0;i<v.length;i++) v[i]-=dot*Q[k][i]
      }
      const norm=Math.hypot(...v)
      if (norm<1e-9*Math.sqrt(rows.length)) return null
      R[j][j]=norm
      const q=v.map(x=>x/norm)
      Q.push(q); projected.push(q.reduce((s,x,i)=>s+x*rows[i].h,0))
    }
    const beta=projected.slice()
    for (let j=size-1;j>=0;j--) {
      for (let k=j+1;k<size;k++) beta[j]-=R[j][k]*beta[k]
      beta[j]/=R[j][j]
    }
    return t=>terms(t,n).reduce((s,v,i)=>s+v*beta[i],0)
  }
  function dense(fn,start=1.4*T,end=4.8*T,step=2) {
    const rows=[]
    for (let t=start; t<=end; t+=step) rows.push({t,h:fn(t)})
    return rows
  }
  function scored(events) {return events.filter(e=>e.t>=1.6*T && e.t<4.6*T)}
  // Ordered one-to-one matching. Prefer more hits, then smaller total time displacement.
  function matchKind(actual, estimate) {
    const m=estimate.length
    const table=Array.from({length:actual.length+1},()=>Array.from({length:m+1},()=>({count:0,cost:0})))
    const better=(a,b)=>a.count>b.count || (a.count===b.count && a.cost<b.cost)
    for (let i=1;i<=actual.length;i++) for (let j=1;j<=m;j++) {
      let best={...table[i-1][j],move:'up'}
      const left=table[i][j-1]
      if (better(left,best)) best={...left,move:'left'}
      const error=Math.abs(actual[i-1].t-estimate[j-1].t)
      const prev=table[i-1][j-1], diag={count:prev.count+1,cost:prev.cost+error,move:'match'}
      if (error<=TOL && better(diag,best)) best=diag
      table[i][j]=best
    }
    const pairs=[]
    for (let i=actual.length,j=m;i&&j;) {
      const move=table[i][j].move
      if (move==='match') pairs.push({truth:actual[--i],pred:estimate[--j]})
      else if (move==='up') i--
      else j--
    }
    return pairs.reverse()
  }
  function hasDouble(events,k) {
    const local=events.filter(e=>Math.abs(e.t-k*T)<T/4)
    const highs=local.filter(e=>e.kind==='high')
    for (let i=0;i<highs.length;i++) for (let j=i+1;j<highs.length;j++) {
      const [a,b]=[highs[i],highs[j]]
      if (b.t-a.t<SEPARATION) continue
      if (local.some(v=>v.kind==='low' && a.t<v.t && v.t<b.t && Math.min(a.h,b.h)-v.h>=HEIGHT)) return true
    }
    return false
  }
  function truthEvents(p) {
    if (p.anomaly) {
      // Finite spacing is documented. Refine each sign-changing derivative bracket by bisection.
      const slope=t=>{
        const z=t-3*T-76
        return -W*Math.sin(W*t)+2*p.b*W*Math.sin(2*W*t)-0.23*z/(49*49)*Math.exp(-0.5*(z/49)**2)
      }
      const out=[]
      let a=1.6*T, sa=slope(a)
      while (a<4.6*T) {
        const b=Math.min(a+.25,4.6*T), sb=slope(b)
        if ((sa>0)!==(sb>0)) {
          let lo=a,hi=b
          while (hi-lo>1e-8) {
            const mid=(lo+hi)/2
            if ((slope(mid)>0)===(sa>0)) lo=mid
            else hi=mid
          }
          const t=(lo+hi)/2
          out.push({t,h:sea(t,p),kind:sa>0?'high':'low'})
        }
        a=b;sa=sb
      }
      return out
    }
    const out=[]
    const add=(t,kind)=>out.push({t,kind,h:sea(t,p)})
    for(const k of [2,3,4]) {
      if (p.b>0.25) {
        const tau=Math.acos(1/(4*p.b))/W
        add(k*T-tau,'high')
        add(k*T,'low')
        add(k*T+tau,'high')
      } else add(k*T,'high')
      add((k+.5)*T,'low')
    }
    return out
  }
  function score(actual,estimate,p) {
    const pairs=['high','low'].flatMap(k=>matchKind(actual.filter(e=>e.kind===k),estimate.filter(e=>e.kind===k)))
    const wrong=[2,3,4].filter(k=>hasDouble(actual,k)!==hasDouble(estimate,k)).length
    return {pairs, wrong, miss:actual.length-pairs.length, extra:estimate.length-pairs.length,
      gapTruth:actual.filter(e=>inGap(e.t,p)).length,
      gapTruthMatched:pairs.filter(e=>inGap(e.truth.t,p)).length,
      gapBothInside:pairs.filter(e=>inGap(e.truth.t,p) && inGap(e.pred.t,p)).length,
      gapPred:estimate.filter(e=>inGap(e.t,p)).length}
  }
  function run(config={}) {
    const p={...defaults,...config}, rows=samples(p), boundary=p.gap ? gapBounds(p) : null
    const actual=truthEvents(p)
    const methods={}
    for (const id of METHODS) {
      const isFit=id==='m2'||id==='m4', fn=isFit?fit(rows,id==='m2'?1:2):null
      const events=scored(isFit ? (fn ? turns(dense(fn),true) : []) : turns(rows,id==='quadratic',boundary))
      methods[id]={events,fn,score:score(actual,events,p)}
    }
    return {p,rows,actual,methods}
  }
  const api={T,W,METHODS,names,defaults,sea,gapBounds,inGap,vertex,turns,fit,dense,run,hasDouble,matchKind,score,truthEvents}
  if (typeof module!=='undefined' && module.exports) module.exports=api
  else root.Tide=api
})(typeof globalThis!=='undefined'?globalThis:this)
