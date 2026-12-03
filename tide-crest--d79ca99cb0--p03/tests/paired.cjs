const test=require('node:test'),assert=require('node:assert/strict')
const evaluate=require('../paired')
test('紧支撑扰动改变真值、保留每条记录及回归分类',()=>{
  for(const amplitude of [0,.1,.35,.5]) {
    const r=evaluate(amplitude),s=r.results
    assert.deepEqual(r.rowsA,r.rowsB)
    assert.equal(s.measurementCount,97)
    assert.equal(s.sampleDifferenceM,0);assert.equal(s.predictionDifferenceM,0)
    assert.equal(s.fitADouble,false);assert.equal(s.fitBDouble,false)
    if(amplitude===0) assert.equal(s.bDouble,false)
    if(amplitude===.35) {
      assert.equal(s.aDouble,false);assert.equal(s.bDouble,true)
      assert.ok(Math.abs(s.extremaB[1].minutesFromCenter-60.99)<.01)
      assert.ok(Math.abs(s.extremaB[2].minutesFromCenter-92.87)<.01)
    }
  }
  for(const n of [NaN,-.001,.501])assert.throws(()=>evaluate(n),RangeError)
})
