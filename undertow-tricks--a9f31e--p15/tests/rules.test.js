const test=require("node:test"), assert=require("node:assert/strict");
const R=require("../engine"),AI=require("../pilot");
test("leader, follow, void, scoring against known examples",()=>{
  assert.deepEqual(R.legal([0,3,11],6),[0,3]);
  assert.deepEqual(R.legal([9,17],6),[9,17]);
  assert.equal(R.winner(1,0,7),0);assert.equal(R.winner(1,0,23),1);
  assert.deepEqual(R.detail({contracts:[[0,2]],history:[{tide:0,winner:0,cards:[0,3]},{tide:0,winner:0,cards:[15,16]},{tide:0,winner:1,cards:[7,18]}]},0,0),{won:2,hits:2,points:-2});
});
test("cannot play unseen/illegal cards or advance early; replay is atomic",()=>{
  const s=R.create("SOUND-2402"); const before=R.record(s);
  assert.throws(()=>R.act(s,99));assert.throws(()=>R.act(s,"next"));
  assert.deepEqual(R.record(s),before);
  R.act(s,AI.choose(R.observe(s,1)));const snap=structuredClone(s);
  assert.throws(()=>R.act(s,8));assert.deepEqual(s,snap);
  assert.throws(()=>R.replay({...before,actions:["oops"]}));assert.throws(()=>R.replay({...before,format:"wrong"}));
  assert.throws(()=>R.create(" "));assert.throws(()=>R.create("x".repeat(49)));
});
test("AI receives fresh public data with identical decisions in concealed alternative worlds",()=>{
  const a=R.create("physics");const b=structuredClone(a);
  [b.hands[0][0],b.deck[17]]=[b.deck[17],b.hands[0][0]];
  b.contracts[0][0]=[0,1,2].find(i=>!a.contracts[0].includes(i));
  const x=R.observe(a,1),y=R.observe(b,1);assert.deepEqual(x,y);assert.equal(AI.choose(x),AI.choose(y));
  x.hand.pop();assert.equal(a.hands[1].length,6);
});
test("off-suit public evidence excludes impossible cards for this tide only",()=>{
  const o={player:0,hand:[13],count:1,contract:0,tide:0,lead:[],history:[{tide:0,leader:0,cards:[1,9],winner:0}]};
  assert(AI.possible(o).every(c=>R.suit(c)!==0));o.tide=1;assert(AI.possible(o).includes(2));
});
test("100 different deals, independent winner and points tally, all replay prefixes",()=>{
  for(let seed=0;seed<100;seed++){
    const s=R.create("t-"+seed),rng=R.random(seed);
    assert.deepEqual(s,R.create("t-"+seed));
    for(const pair of s.contracts)assert.equal(new Set(pair).size,2);
    while(s.phase!=="end"){
      if(s.phase==="play"){
        const h=s.hands[s.turn],lead=s.lead[0],same=h.filter(c=>Math.floor(c/8)===Math.floor(lead/8)),valid=same.length?same:h;
        R.act(s,valid[Math.floor(rng()*valid.length)]);
      }else R.act(s,"next");
      assert.deepEqual(R.replay(R.record(s)),s);
    }
    assert.equal(s.history.length,12);assert.equal(s.actions.length,35);assert.throws(()=>R.act(s,"next"));
    for(let t=0;t<2;t++)for(let p=0;p<2;p++){
      let score=0;for(const h of s.history.filter(h=>h.tide===t)){
        const [a,b]=h.cards;const w=a>>3===b>>3&&b>a?1-h.leader:h.leader;
        assert.equal(h.winner,w);if(w===p)score+=1-2*[a,b].filter(c=>c>>3===s.contracts[t][p]).length;
      }
      assert.equal(R.detail(s,t,p).points,score);
    }
  }
});
test("unicode deal seeds use both surrogate code units; original replay remains exact",()=>{
  const newer=R.create("太阳🌊"), other=R.create("太阳🌴");
  assert.notEqual(R.hash(newer.seed),R.hash(other.seed));
  assert.notDeepEqual(newer.deck,other.deck);
  assert.equal(R.record(newer).format,"undertow-2");
  const old={format:"undertow-1",seed:"太阳🌊",actions:[0,1,"next",3,2,"next",6,10,"next",7,12,"next",17,18,"next",14,21,"next",4,9,"next",5,11,"next",8,19,"next",13,20,"next",15,22,"next",16,23]};
  const end=R.replay(old);
  assert.deepEqual(end.deck,[17,21,1,6,7,3,0,2,14,12,10,18,4,8,15,5,16,13,20,11,23,22,9,19]);
  assert.equal(end.phase,"end");assert.deepEqual(R.record(end),old);
  assert.deepEqual([0,1].map(p=>[0,1].map(t=>R.detail(end,t,p).points)),[[0,1],[2,-3]]);
});
