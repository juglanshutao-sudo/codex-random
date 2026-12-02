const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const q = require('../score.js');

for (const name of ['relay', 'unison', 'broken']) {
  const fixture = JSON.parse(fs.readFileSync(path.join(__dirname,'../examples',name+'.json'),'utf8'));
  assert.deepEqual(q.study(name), q.validate(fixture));
}
const base = q.study(), entries = s => Object.fromEntries(q.resolve(s).starts);
assert.deepEqual(entries(base),{a1:1,b1:3,c1:6,d1:9,a2:9,b2:12});
base.cues[0].count++;
assert.deepEqual(entries(base),{a1:2,b1:4,c1:7,d1:9,a2:10,b2:13});
assert.equal(q.resolve(base).errors.size,0);
const broken = q.resolve(q.study('broken'));
assert.deepEqual([...broken.starts],[['d1',9]]);
assert.match(broken.errors.get('c1')[0],/Cycle/);
assert.match(broken.errors.get('b2')[0],/Waiting/);
const missing=q.study();missing.cues.shift();
assert.match(q.resolve(missing).errors.get('b1')[0],/Missing/);
assert.match(q.resolve(missing).errors.get('c1')[0],/Waiting/);
const same=q.study('unison');same.cues[1].dancer='A';same.cues[0].count=2;
assert.match(q.resolve(same).errors.get('a1')[0],/Overlaps/);
same.cues[0].count=1;assert.equal(q.resolve(same).errors.size,0);
same.cues[2].count=14;assert.match(q.resolve(same).errors.get('c1')[0],/after/);
same.cues[2].count=13;assert.equal(q.resolve(same).errors.size,0);
for (const change of [s=>s.bpm=201,s=>s.cues[0].x=-1,s=>s.cues[0].move=['step'],s=>s.cues[0].id=s.cues[1].id,s=>s.cues[0].count=1.5,s=>s.home.pop(),s=>s.format='invalid']) {
  const s=q.study();change(s);assert.throws(()=>q.validate(s));
}
// Independent fixed-point oracle across reordered mixed anchored and cyclic graphs.
let seed=461, trials=0;
const rand=n=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return Math.floor(seed/4294967296*n)};
for(let run=0;run<500;run++){
  const s=q.study('unison'),n=1+rand(16);
  s.cues=Array.from({length:n},(_,i)=>{
    const fixed=rand(3)===0;
    return {id:'q'+i,dancer:q.dancers[rand(4)],move:Object.keys(q.moves)[rand(4)],source:fixed?null:'q'+rand(n+1),count:fixed?1+rand(16):rand(5),x:rand(101),y:rand(101)};
  }).reverse();
  const oracle={};
  for(let pass=0;pass<n;pass++){
    for(const c of s.cues) {
      const parent=s.cues.find(p=>p.id===c.source);
      if(c.source===null)oracle[c.id]=c.count;
      else if(Object.hasOwn(oracle,c.source)) oracle[c.id]=oracle[c.source]+({drop:2,step:2,turn:3,reach:1})[parent.move]+c.count;
    }
  }
  assert.deepEqual(entries(s),oracle);trials++;
}
const cross=q.study('unison');
cross.home=[[0,10],[100,10],[0,75],[100,90]];
cross.cues=cross.cues.slice(0,2);
Object.assign(cross.cues[0],{count:2,x:100,y:10});Object.assign(cross.cues[1],{count:2,x:0,y:10});
let near=q.proximity(cross,q.resolve(cross));
assert.deepEqual(near,[{pair:'AB',beat:4,distance:0}]);
cross.home[1][1]=18;cross.cues[1].y=18;
assert.equal(q.proximity(cross,q.resolve(cross)).length,0);
// Minimum occurs between count ticks. Two floor units of vertical clearance.
Object.assign(cross.cues[1],{x:23,y:12});cross.home[1][1]=12;
near=q.proximity(cross,q.resolve(cross));
assert.ok(Math.abs(near[0].beat-(2+400/177))<1e-10);
assert.equal(near[0].distance,2);
console.log('Three saved studies, goldens, invalid score recovery, scheduling boundaries: PASS');
console.log(trials+' seeded independent fixed-point comparisons: PASS');
console.log('Crossing, clearance and sub-count minimum-distance checks: PASS');
