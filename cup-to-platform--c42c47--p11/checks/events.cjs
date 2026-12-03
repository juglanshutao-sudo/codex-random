const E=require('../engine.js'), {summarize}=require('../replay.js'),assert=require('node:assert/strict');
const l=E.levels[0],results=[];
const cases=[
  ['练习',[1,0,0,0,-1,0],{spill:27,exceed:480,settle:-1}],
  ['三星',[1,1,-1,-1,0,0],{spill:27,exceed:334,settle:361}],
  ['空谱',Array(6).fill(0),{spill:-1,exceed:-1,settle:-1}]
];
for(const [name,seq,expected] of cases){
 const trace=E.replay(l,seq),result=summarize(l,seq,trace);
 assert.deepEqual(result.events,expected);
 if(expected.spill>=0){assert(trace[expected.spill-1].lost===0);assert(trace[expected.spill].lost>0);}
 if(expected.exceed>=0){assert(trace[expected.exceed].amp>l.limit);assert(trace.slice(expected.exceed+1).every(s=>s.amp<=l.limit));}
 if(expected.settle>=0){assert.equal(trace[expected.settle].quiet,1);assert.equal(trace.at(-1).quiet,trace.length-expected.settle);}
 results.push({name,seq,events:result.events,sample371:trace[371],stars:E.judge(l,trace.at(-1)).stars});
}
console.log(JSON.stringify(results,null,2));
