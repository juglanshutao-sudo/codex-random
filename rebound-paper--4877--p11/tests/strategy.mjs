import assert from 'node:assert/strict';
import {start,play,rebuild,legal,rng} from '../engine.mjs';
import {setup,computer,scoringChain} from '../strategy.mjs';
const summary={seededSetups:0,endings:0,fullMatches:0,maxSearchNodes:0,longest:0,distinctSetups:{}};
for(const kind of ['midfield','finish']){
  const unique=new Set();
  for(const seed of [...Array(128).keys(),4294967295]){
    const dirs=setup(kind,seed),s=rebuild(dirs);
    assert.deepEqual(setup(kind,seed),dirs);assert.equal(s.turn,0);assert.equal(s.result,null);assert.ok(legal(s).length>=2);
    unique.add(dirs.join(''));summary.seededSetups++;
    if(kind==='finish'){
      const chain=scoringChain(s,3);assert.ok(chain&&chain.length>=2);
      let last=s;for(const d of chain){assert.equal(last.turn,0);last=play(last,d);}
      assert.deepEqual(last.result,{winner:0,reason:'goal'});summary.endings++;
    }
  }
  summary.distinctSetups[kind]=unique.size;
}
for(let seed=0;seed<20;seed++){
  const random=rng(seed);let s=start();const hist=[];
  while(!s.result){
    let d;
    if(s.turn===0){const options=legal(s);d=options[Math.floor(random()*options.length)].d;}
    else{const ai=computer(s,seed);assert.deepEqual(computer(s,seed),ai);assert.ok(ai.nodes<=584);summary.maxSearchNodes=Math.max(summary.maxSearchNodes,ai.nodes);d=ai.d;}
    hist.push(d);s=play(s,d);
  }
  assert.deepEqual(rebuild(hist),s);summary.fullMatches++;summary.longest=Math.max(summary.longest,hist.length);
}
console.log(JSON.stringify(summary,null,2));
