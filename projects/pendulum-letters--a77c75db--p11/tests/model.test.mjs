import test from 'node:test';
import assert from 'node:assert/strict';
import {PRESETS,readScore,point,compile,intervals,RATE,DURATION,BEATS} from '../model.mjs';
test('three scores round trip exactly and independently',()=>{
  for(const score of PRESETS) {
    const clean=readScore(JSON.parse(JSON.stringify(score)));
    assert.deepEqual(clean,score);
    clean.gate[0]=0;assert.equal(score.gate[0],1);
  }
});
test('invalid versions, nonfinite or off-grid settings and gate entries rejected',()=>{
  for (const patch of [{version:'next'},{fx:NaN},{dy:-1},{plates:2.5},{fx:.6815},{title:'\n'},{gate:Array(12).fill(true)},{gate:[1]}]) {
    assert.throws(()=>readScore({...PRESETS[0],...patch}));
  }
});
test('equality at three analytic times for uncoupled undamped axes',()=>{
  const score={...PRESETS[0],fx:1,fy:1,phase:0,dx:0,dy:0};
  for(const t of [0,.25,72]) {
    const ax=328*Math.sin(2*Math.PI*t+.2), ay=185*Math.sin(2*Math.PI*t);
    const [x,y]=point(score,t,0);
    assert.ok(Math.abs(x-(500+ax*Math.cos(.13)+ay*Math.sin(.13)))<1e-9);
    assert.ok(Math.abs(y-(348-ax*Math.sin(.13)+ay*Math.cos(.13)))<1e-9);
  }
});
test('decay acts on each physical axis independently',()=>{
  const base={...PRESETS[0],dx:0,dy:0};
  const unrotate=(p)=>[(p[0]-500)*Math.cos(.13)-(p[1]-348)*Math.sin(.13),(p[0]-500)*Math.sin(.13)+(p[1]-348)*Math.cos(.13)];
  const t=11.4, [x,y]=unrotate(point(base,t,0)),[dx,dy]=unrotate(point({...base,dx:.03},t,0));
  assert.ok(Math.abs(dx-x*Math.exp(-t*.03))<1e-9 && Math.abs(dy-y)<1e-9);
});
test('pen-up creates exact independent ranges, including edges and silent sheets',()=>{
  assert.deepEqual(intervals([0,1,1,0,0,1,0,0,0,0,0,1]),[[6,18],[30,36],[66,72]]);
  assert.deepEqual(compile({...PRESETS[0],gate:Array(12).fill(0)}),[[],[]]);
  assert.deepEqual(intervals(Array(12).fill(1)),[[0,72]]);
});
test('each plate starts and ends on the analytic trajectory on the score grid',()=>{
  const s=PRESETS[0],paths=compile(s);
  for(const [k,strokes] of paths.entries()) for(const {start,end,xy} of strokes) {
    assert.deepEqual(Array.from(xy.slice(0,2)),point(s,start,k));
    assert.deepEqual(Array.from(xy.slice(-2)),point(s,end,k));
    assert.equal(xy.length,2*((end-start)*RATE+1));
  }
  assert.notDeepEqual(point(s,3,0),point(s,3,1));
  assert.deepEqual(point({...s,offset:0},3,0),point({...s,offset:0},3,1));
  assert.equal(DURATION/BEATS,6);
});
test('sampled extreme frequency/damping settings stay below 0.31 units chord error',()=>{
  for(const fx of [.25,1.5]) for(const fy of [.25,1.5])
    for(const d of [0,.04]) for(const phase of [0,90,180]) {
      const score={...PRESETS[0],fx,fy,dx:d,dy:d,phase};
      for(let i=0;i<RATE*2;i++) {
        const a=point(score,i/RATE,1),b=point(score,(i+1)/RATE,1),m=point(score,(i+.5)/RATE,1);
        assert.ok(Math.hypot((a[0]+b[0])/2-m[0],(a[1]+b[1])/2-m[1])<.31);
      }
    }
});
test('legacy whitespace titles normalize without changing the score or existing ordinary spaces',()=>{
  const source={...PRESETS[2],title:'  西\t\t港\r\n回信  '};
  const clean=readScore(source);
  assert.deepEqual(clean,{...PRESETS[2],title:'西 港 回信'});
  assert.deepEqual(readScore(clean),clean);
  assert.equal(readScore({...source,title:'夜  航'}).title,'夜  航');
  assert.throws(()=>readScore({...source,title:'西\u0000港'}));
  assert.throws(()=>readScore({...source,title:'\t\n'}));
});
