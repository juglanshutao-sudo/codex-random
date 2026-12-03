const assert=require('node:assert/strict'),E=require('../engine.js');
const l=E.levels[0],bad=E.replay(l,[1,0,0,0,-1,0]),good=E.replay(l,[1,1,-1,-1,0,0]);
const crossing=bad[371],back=E.replay(l,[-1,0,0,0,0,0])[60];
assert(Math.abs(crossing.slope)<.001&&crossing.amp>2*l.limit&&crossing.quiet===0);
assert(back.v<0&&!E.judge(l,back).checks.speed);
assert(!E.judge(l,bad.at(-1)).win&&E.judge(l,good.at(-1)).stars===3);
console.log(JSON.stringify({level:l.name,limit:l.limit,crossing,back,fail:E.judge(l,bad.at(-1)),pass:E.judge(l,good.at(-1))},null,2));
