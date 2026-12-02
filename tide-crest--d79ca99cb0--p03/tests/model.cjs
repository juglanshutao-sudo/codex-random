const test=require('node:test'),assert=require('node:assert/strict')
const {T,run,vertex,fit,matchKind,hasDouble,inGap}=require('../model')
test('非等距采样精确恢复二次顶点',()=>{
  const [a,b,c]=[1,4,8].map(t=>({t,h:7-(t-3)**2}))
  assert.deepEqual(vertex(a,b,c),{t:3,h:7})
})
test('不同采样相位恢复解析双峰与峰谷回落',()=>{
  const r=run({b:.4,gap:0,noise:0})
  const peakTime=Math.acos(1/(4*.4))*T/(2*Math.PI)
  for (const id of ['m4']) {
    const peaks=r.methods[id].events.filter(e=>e.kind==='high')
    assert.equal(peaks.length,6)
    for (const [i,e] of peaks.entries()) {
      const target=(2+Math.floor(i/2))*T+(i%2?1:-1)*peakTime
      assert.ok(Math.abs(e.t-target)<.06)
      assert.ok(Math.abs(e.h-.7125)<1e-5)
    }
  }
})
test('三种分岔状态与缺口标志',()=>{
  for (const [b,d] of [[.18,false],[.26,false],[.32,true]]) {
    const r=run({b}); assert.equal(hasDouble(r.actual,3),d)
    for (const id of ['sample','quadratic']) assert.ok(r.methods[id].events.every(e=>!inGap(e.t,r.p)))
    assert.ok(r.rows.every(e=>!inGap(e.t,r.p)))
  }
})
test('秩亏显式返回空且匹配按数量优先再最小化总误差',()=>{
  assert.equal(fit(Array(8).fill({t:0,h:1}),2),null)
  const ts=a=>a.map(t=>({t}))
  const out=matchKind(ts([0,43]),ts([28,65]))
  assert.deepEqual(out.map(q=>[q.truth.t,q.pred.t]),[[0,28],[43,65]])
  assert.equal(matchKind(ts([0,5]),ts([3]))[0].truth.t,5)
})
test('临界附近的解析极值与可辨双峰分开',()=>{
  for (const [b,n] of [[.25,6],[.250001,12],[.25001,12],[.26,12]]) {
    const r=run({b})
    assert.equal(r.actual.length,n)
    const center=r.actual.filter(e=>Math.abs(e.t-3*T)<T/4)
    assert.deepEqual(center.map(e=>e.kind),n===6?['high']:['high','low','high'])
    assert.equal(hasDouble(center,3),false)
    if(n===12) assert.ok(Math.abs(center[0].t-3*T+Math.acos(1/(4*b))*T/(2*Math.PI))<1e-9)
  }
})
test('缺口边缘配对显式区分两侧位置',()=>{
  const M=require('../model'),p={...M.defaults}
  const edge=M.gapBounds(p)[0]
  const score=M.score([{kind:'high',t:edge+3,h:1}],[{kind:'high',t:edge-2,h:1}],p)
  assert.equal(score.gapTruthMatched,1)
  assert.equal(score.gapBothInside,0)
  assert.equal(score.gapPred,0)
})
