const assert = require('node:assert/strict');
require('../engine.js'); require('../routes.js');
const pcs={C:[0,4,7],Am:[0,4,9],F:[0,5,9],Dm:[2,5,9],Gm:[2,7,10],G:[2,7,11],Em:[4,7,11],A:[1,4,9],B:[3,6,11],'B♭':[2,5,10]};
const reports=[];
for(const r of FERRY_ROUTES){
  const wins=[],dead=[],rejections={hold:0,cap:0,budget:0};
  function visit(prev,step,used,path){
    if(step===r.stops.length){wins.push({path,cost:used});return;}
    const stop=r.stops[step]; let legal=0;
    for(const [i,next] of stop.options.entries()){
      assert(next[0]<next[1]&&next[1]<next[2]);
      assert.deepEqual(next.map(n=>n%12).sort((a,b)=>a-b),pcs[stop.chord]);
      const distance=next.map((n,j)=>Math.abs(n-prev[j]));
      const cost=distance.reduce((a,b)=>a+b);
      const errors=[distance.filter(d=>!d).length<stop.hold,Math.max(...distance)>r.cap,used+cost>r.budget];
      for(const [k,key] of ['hold','cap','budget'].entries())if(errors[k])rejections[key]++;
      const game=Ferry.state(r,path);
      assert.equal(game.options[i].reasons.length,errors.filter(Boolean).length);
      assert.equal(game.left,r.budget-used);
      if(!errors.includes(true)){legal++;visit(next,step+1,used+cost,[...path,i]);}
      else assert.deepEqual(Ferry.state(r,[...path,i]).path,path);
    }
    if(!legal)dead.push(path);
    assert.equal(Ferry.state(r,path).stuck,!legal);
  }
  visit(r.start,0,0,[]);
  wins.sort((a,b)=>a.cost-b.cost);
  assert(new Set(wins.map(w=>w.cost)).size>=2);
  assert(wins.every(w=>Ferry.state(r,w.path).done));
  reports.push({route:r.name,budget:r.budget,solutions:wins.length,best:wins[0],alternate:wins.at(-1),legalDeadEnds:dead,rejectedEdges:rejections});
}
assert(reports.some(r=>r.legalDeadEnds.length));
assert.deepEqual(Ferry.validSave(FERRY_ROUTES,{version:1,current:55,records:{0:[99]},paths:{0:[9]}}),{version:1,current:0,records:{},paths:{}});
console.log(JSON.stringify(reports,null,2));
