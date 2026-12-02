import assert from 'node:assert/strict';
import {trace,circleEntry,positionAt} from '../physics.mjs';
const pt=(x,y,r)=>({x,y,r});
const base={targets:[pt(755,365,8)]};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-6, a+' vs '+b);
let t=trace(base,pt(100,100),0,180,100,150);
close(t.pos.x,72); close(t.pos.y,100); assert.equal(t.events[0].kind,'rail');
t=trace(base,pt(111,111),0,135,100,200*Math.SQRT2);
close(t.pos.x,111); close(t.pos.y,111); assert.deepEqual(t.events.map(e=>e.kind),['rail']);
console.log('直库 72,100；精确角点往返 111,111 且只记库一次');
close(circleEntry(pt(0,11),pt(1,0),pt(100,0),11),100);
assert.equal(circleEntry(pt(0,11.1),pt(1,0),pt(100,0),11),Infinity);
t=trace({...base,holes:[pt(350,80,1)]},pt(30,80),0,0,100,1000);
assert.equal(t.result,'hazard'); close(t.pos.x,338);
t=trace({...base,bars:[{a:pt(350,20),b:pt(350,160),r:1}]},pt(30,80),0,0,100,350);
close(t.pos.x,296); assert.equal(t.events[0].kind,'bumper');
console.log('正切与离切 0.1 可区分；高速 1 单位陷阱在 x=338 截停；细挡板后退至 x=296');
t=trace({targets:[pt(400,100,12),pt(200,100,12)]},pt(80,100),0,0,100,1350);
assert.deepEqual(t.events.map(e=>e.kind),['early','target','rail','target']); assert.equal(t.result,'won');
const seen=new Set();
for(const hz of [30,60,144]){
  for(let frame=0;frame<hz*2;frame++) positionAt(t,t.distance*frame/(hz*2));
  seen.add(JSON.stringify(positionAt(t,t.distance)));
}
assert.equal(seen.size,1); console.log('错序后出圈再进入才得分；30/60/144 Hz 抽样端点一致');
