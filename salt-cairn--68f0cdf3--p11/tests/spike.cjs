const assert = require('node:assert/strict');
const R = require('../engine.js');
let early = 0, premium = 0;
for (let k=0; k<256; k++) {
  const seed = 'coast-' + k, sch = R.schedule(seed);
  for (const target of [0,1]) {
    const actions = [];
    let s = R.initial(seed);
    const step = a => {actions.push(a); s=R.apply(s,sch,a);};
    for (let i=0; i<4; i++) {
      const recipe=sch.manifests[i].orders[target].recipe;
      const [first,next]=sch.rolls.slice(i*2,i*2+2);
      if(target===0) {
        const c=recipe.findIndex(n=>n>0);
        step(['place',first.indexOf(recipe[c]),c]);step(['ship',0]);step(['tide']);step(['tide']);early++;
      } else {
        let witness;
        for(let a=0;a<3;a++) for(let b=0;b<3;b++) if(a!==b && recipe[a] && recipe[b])
          for(let d=0;d<3;d++) for(let e=0;e<3;e++) for(let f=0;f<3;f++)
            if(e!==f && first[d]+next[e]===recipe[a] && next[f]===recipe[b]) witness={a,b,d,e,f};
        assert.ok(witness);
        const {a,b,d,e,f}=witness;
        step(['place',d,a]);step(['tide']);step(['place',e,a]);step(['place',f,b]);step(['ship',1]);step(['tide']);premium++;
      }
    }
    assert(s.done);assert.equal(s.delivered.filter(Boolean).length,4);
    assert.deepEqual(R.replay({format:'salt-cairn/1',seed,actions}),s);
  }
}
console.log('256 seeds, 512 complete runs. Exact deliveries from empty basins:',early,'early singles and',premium,'blends. Replay equality verified.');
