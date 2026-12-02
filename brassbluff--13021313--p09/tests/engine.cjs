const assert=require('node:assert/strict'), G=require('../engine.js');
assert.equal(G.offers(null).length,48);assert.deepEqual(G.offers({q:8,f:6}),[]);
assert(G.legal({q:2,f:1},{q:1,f:6}));
for(const b of [{q:0,f:1},{q:1,f:7},{q:2,f:0},{q:1,f:1.5},{q:'1',f:1}]) assert(!G.legal(b,null));
for(let unknown=0;unknown<=4;unknown++){
  const table=Array(unknown+1).fill(0);
  for(let i=0;i<6**unknown;i++) {
    let n=i,count=0;
    for(let j=0;j<unknown;j++){count+=n%6===0;n=Math.floor(n/6);}
    table[count]++;
  }
  for(let q=1;q<=8;q++) assert(Math.abs(G.odds([1,3,4],unknown,{q,f:1})-table.slice(q-1).reduce((a,b)=>a+b,0)/6**unknown)<1e-12);
}
const s=G.create('privacy');const previous=G.view(s,1);s.round.hands[0]=[6,5,5,4];
assert.deepEqual(G.view(s,1),previous);assert.deepEqual(G.policy(G.view(s,1),G.stream('t')),G.policy(previous,G.stream('t')));
const sample=G.create('courier'); G.move(sample,{type:'inspect'});G.move(sample,{type:'inspect'});
assert.throws(()=>G.move(sample,{type:'inspect'}));assert.deepEqual(sample.seals[0],0);
assert.deepEqual(G.replay(G.pack(sample)),sample);
const summaries={};
for(const level of G.levels){
  let wins=0,rounds=0,actions=0;
  for(let i=0;i<200;i++){
    let g=G.create('case-'+i,level);
    while(g.phase!=='end'){
      const action=g.phase==='settled'?{type:'next'}:G.policy(G.view(g,0),G.stream('challenger-'+i+'-'+g.moves.length));
      G.move(g,action);
      assert(g.moves.length<=270);
    }
    assert.deepEqual(G.replay(G.pack(g)),g);
    assert(g.round.number>=3&&g.round.number<=5);
    assert.throws(()=>G.move(g,{type:'next'}));
    wins+=g.standing[0]>0;rounds+=g.round.number;actions+=g.moves.length;
  }
  summaries[level]={matches:200,playerWins:wins,rounds,actions};
}
assert.throws(()=>G.replay({version:1,seed:'q',level:'x',moves:[]}));
assert.throws(()=>G.replay({version:1,seed:'q',level:G.levels[0],moves:[{type:'next'}]}));
console.log('All boundary, odds, privacy, budget and replay checks passed.',JSON.stringify(summaries));

const digest=require('node:crypto').createHash;
const oldRecord=require('../evidence/v1/sample-match.json');
const hashes=require('./legacy-digests.json');
for(let i=0;i<hashes.length;i++){
  const position=G.replay({...oldRecord,moves:oldRecord.moves.slice(0,i+1)});
  assert.equal(digest('sha256').update(JSON.stringify(position)).digest('hex'),hashes[i]);
  assert.equal(G.pack(position).version,1);
}
assert.equal(G.create('latest').version,2);
assert.throws(()=>G.replay({...oldRecord,version:3}));
console.log('All 11 original decision states match their frozen V1 hashes.');

// Substitute every hidden human die, preserving inspected faces, after public history.
let checked=0;
for(let i=0;i<50;i++){
  const g=G.create('privacy-boundary-'+i);
  while(g.phase!=='end'){
    if(g.phase==='settled'){G.move(g,{type:'next'});continue;}
    const original=G.view(g,1), changed=structuredClone(g);
    const hiddenFrom=changed.round.exposed[0].length;
    for(let j=hiddenFrom;j<4;j++) changed.round.hands[0][j]=changed.round.hands[0][j]%6+1;
    const redacted=G.view(changed,1), stream='same-tie-breaks-'+checked;
    assert.deepEqual(redacted,original);
    assert.deepEqual(G.policy(redacted,G.stream(stream)),G.policy(original,G.stream(stream)));
    G.move(g,G.policy(G.view(g,0),G.stream('player-'+i+'-'+checked)));
    checked++;
  }
}
console.log('Privacy substitutions left',checked,'policy observations and decisions unchanged.');
