const test=require('node:test'), assert=require('node:assert/strict');
const {validate,inspect,compare,convert,calibration,csv}=require('../model.js');
const sample=()=>JSON.parse(JSON.stringify(require('../examples/training.json')));
test('16 孔样本：只有右侧 04 变化，左右平均分别计算',()=>{
 const w=validate(sample()), r=compare(w,0,1);
 assert.equal(r.rows.filter(x=>x.delta!==0).length,1); assert.equal(r.rows[3].delta,33.75);
 assert.equal(r.rows[3].side,'R'); assert.equal(r.stats.L.mean,r.priorStats.L.mean);
 assert.equal(r.rows[3].previous,75); assert.equal(r.rows[3].kgf,108.75);
 assert.equal(r.rows[0].targetPct,null); assert.notEqual(r.rows[3].targetPct,r.rows[3].sidePct);
});
test('正向和反向插值，端点与超量程',()=>{
 const t=sample().tables[0]; assert.equal(convert(12,t),50); assert.equal(convert(10,t),40);assert.equal(convert(30,t),140);
 t.points=[[10,120],[20,80],[30,60]]; calibration(t);assert.equal(convert(15,t),100);assert.equal(convert(21,t),78);assert.equal(convert(31,t),null);assert.equal(convert(9,t),null);
 t.points[2][1]=81;assert.throws(()=>calibration(t),/单调/);
});
test('缺读、超量程和重号单独保留',()=>{
 const w=sample(), p=w.passes[1];p.readings.shift();p.readings[0].raw=900;p.readings.push({pos:3,raw:14});
 const r=compare(w,0,1);assert.deepEqual(r.rows.slice(0,3).map(x=>x.why),['本轮缺读','本轮超量程','本轮重号']);assert.equal(r.stats.L.count,6);assert.equal(r.stats.L.complete,false);
});
test('清点基准不同、同轮、仪器/材料/线径/表号不匹配',()=>{
 for(const k of ['wheel','origin','view','direction','sides']){const w=sample();w.passes[1].basis[k]=k==='sides'?'RL'.repeat(8):'changed';assert.ok(compare(w,0,1).rows.every(x=>x.delta===null));}
 for(const k of ['instrument','material','diameter','table']){const w=sample();w.passes[1].setup.R[k]='other';assert.equal(inspect(w,w.passes[1]).rows[1].status,'标定不匹配');}
 assert.equal(compare(sample(),1,1).rows[0].why,'同一轮次');
});
test('CSV 空值与重号保留；无效输入拒绝',()=>{
 assert.deepEqual(csv('pos,raw\n4,17.5\n4,\n'),[{pos:4,raw:17.5},{pos:4,raw:null}]);
 for(const l of ['x,y','pos,raw\n1,NaN','pos,raw\n1.5,0','pos,raw\n1,0,0'])assert.throws(()=>csv(l));
 const w=sample();w.passes[0].readings[0].pos=99;assert.throws(()=>validate(w),/整数孔位/);
});
test('交错缺测分侧配对，整侧均值可变而共同两根持平',()=>{
 const w=validate(structuredClone(require('../examples/partial-pair.json')));
 const r=compare(w,0,1);
 assert.equal(r.priorStats.L.mean,90);assert.ok(r.stats.L.mean>120);
 assert.deepEqual(r.paired.L,{count:2,total:4,beforeCount:3,afterCount:3,beforeMean:115,afterMean:115,meanDelta:0,reason:''});
 assert.deepEqual(r.paired.R,{count:0,total:4,beforeCount:2,afterCount:2,beforeMean:null,afterMean:null,meanDelta:null,reason:'无共同有效孔位'});
 const restored=compare(validate(JSON.parse(JSON.stringify(w))),0,1);
 assert.deepEqual(restored.paired,r.paired);
 w.passes[1].basis.direction='逆时针';assert.equal(compare(w,0,1).paired.L.reason,'清点基准不同');
 assert.equal(compare(w,0,0).paired.L.reason,'同一轮次');
});
test('完整两轮的左侧变化为零，右侧增加量使用八根分母',()=>{
 const r=compare(sample(),0,1);assert.equal(r.paired.R.meanDelta,33.75/8);
 assert.equal(r.paired.L.meanDelta,0);assert.equal(r.paired.R.count,8);
});
test('位置图带内、带边、超过允差、缺目标、超量程分别编码',()=>{
 const {bandMark}=require('../model.js');
 const row={status:'有效',sidePct:10+1e-14,targetPct:null};
 assert.equal(bandMark(row,'side',10).className,'inside');
 assert.equal(bandMark(row,'target',10).label,'未设目标');
 assert.equal(bandMark({...row,sidePct:-10.01},'side',10).mark,'↓');
 assert.equal(bandMark({...row,targetPct:11},'target',10).mark,'↑');
 assert.equal(bandMark({...row,status:'超量程'},'target',10).mark,'!');
 assert.equal(bandMark(row,'position',10).mark,'');
});
