const assert = require("node:assert/strict");
const story = require("../story.js"), score = require("../mechanism.js")(story), run = require("../delay.js");
let trials = 0, edges = 0;
for (let j=1;j<score.stops.length-1;j++) {
  const target = score.stops[j], prev = score.stops[j-1], deadline = target.last-prev.last;
  for (let w=0;w<6;w++) {
    const control = run(story,score,j,w,0);
    assert.deepEqual(control.frames.map(f=>f.pos),score.frames.slice(prev.last,target.last+1).map(f=>f.pos));
    for (let lag=0;lag<=deadline;lag++) {
      const r = run(story,score,j,w,lag);
      const expectedFirst = Math.max(...target.travel.map((d,i)=>d+(i===w&&d>0 ? lag : 0)));
      assert.equal(r.count,Math.max(0,deadline-expectedFirst+1));
      assert.equal(r.first,expectedFirst<=deadline?expectedFirst:-1);
      for (let t=1;t<r.frames.length;t++) {
        for (let i=0;i<6;i++) {
          const size=story.rings[i].length, a=r.frames[t-1].pos[i], b=r.frames[t].pos[i];
          assert([0,1].includes((b-a+size)%size));
          if (i!==w) assert.equal(b,control.frames[t].pos[i]);
        }
        edges++;
      }
      trials++;
    }
  }
}
const which=(j,w,lag)=> {
  const trial=run(story,score,j,w,lag);
  return {word:score.stops[j].word,wheel:w+1,delay:lag,first:trial.first,readableTicks:trial.count,deadline:trial.deadline,lastWord:trial.frames.at(-1).word};
};
console.log(JSON.stringify({trials,edges,examples:[which(1,1,0),which(1,1,4),which(1,1,7),which(2,1,9)]},null,2));
