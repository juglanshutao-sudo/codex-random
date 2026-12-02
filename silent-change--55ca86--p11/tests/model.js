'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const S=require('../engine');
const [a,b,p]=S.plots;
for(const [i,plot] of S.plots.entries()){
  const proof=S.search(plot);
  assert.equal(proof.path.length,[3,4,6][i]);
  assert.equal(proof.count,[4,10,2][i]);
  assert.equal(S.replay(plot,proof.path).win,true);
  assert.deepEqual(S.search({...plot,limit:plot.limit-1}).path,null);
  console.log(plot.id,JSON.stringify(proof));
}
function test(label,state,beat,cmd,expected){
  const old=state.slice();
  const out=S.advance(p,state,beat,cmd);
  assert.equal(out.code||'ok',expected);
  assert.deepEqual(state,old);
  console.log(label,expected,out.message||out.state.join('/'));
}
test('quiet copper move',p.start,1,['C','hold'],'noise');
test('quiet felt roll',p.start,1,['hold','C'],'ok');
test('off-pad flip',p.start,2,['flip','hold'],'clearance');
test('quiet lock',['T',0,'R',0],1,['flip','hold'],'noise');
test('actor origin',['L',0,'R',0],3,['P','hold'],'actor');
test('actor destination',['P',0,'R',0],3,['L','hold'],'actor');
test('occupied',['C',0,'R',0],2,['hold','C'],'occupied');
test('head-on',['C',0,'R',0],2,['R','C'],'swap');
test('following',['C',0,'R',0],2,['T','C'],'ok');
test('non-edge',p.start,2,['R','hold'],'track');
test('too late',p.start,7,['hold','hold'],'deadline');
assert.equal(S.replay(p,{}).error.code,'format');
assert.equal(S.replay(p,[[]]).error.code,'format');
assert.equal(S.replay(p,[['hold','C'],['C','L']]).beat,2);
const main=JSON.parse(fs.readFileSync(require.resolve('../demo/lights-up.json'),'utf8'));
assert.equal(S.replay(p,main).win,true);
const other=main.map(pair=>[...pair]);
other[4][1]='R';other[5][1]='hold';
assert.equal(S.replay(p,other).win,true);
console.log('两条六拍谱均已重放。');
