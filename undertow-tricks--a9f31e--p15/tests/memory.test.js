const assert=require("node:assert/strict");
const R=require("../engine"),P=require("../pilot");
const counts={seeds:100,observations:0,earlyAmbiguous:0,lateExact:0,voidWitnesses:0};
for(let seed=0;seed<counts.seeds;seed++){
  const s=R.create("chart-"+seed), rng=R.random(seed);
  while(true){
    for(const p of [0,1]){
      const o=R.observe(s,p), table=P.notebook(o), hidden=s.hands[1-p], stock=s.tide===0?s.deck.slice(12):[];
      counts.observations++;
      assert.equal(table.cards.length,24);
      table.cards.forEach((kind,c)=>{
        if(kind==="stock") assert(stock.includes(c));
        if(kind==="mine") assert(s.hands[p].includes(c));
        if(kind==="opponent") assert(hidden.includes(c));
        if(hidden.includes(c)) assert(["opponent","possible"].includes(kind));
        if(kind==="table") assert(s.lead.includes(c));
        if(kind==="played") assert(s.history.some(t=>t.cards.includes(c)));
      });
      if(s.tide===0 && table.possible)counts.earlyAmbiguous++;
      if(s.tide===1){
        assert.deepEqual(R.deck.filter(c=>table.cards[c]==="opponent"),hidden.slice().sort((a,b)=>a-b));
        assert(!table.possible);counts.lateExact++;
      }
      for(const [st,n] of table.voids){
        const t=s.history.filter(x=>x.tide===s.tide)[n-1];
        assert.equal(t.leader,p);assert.equal(R.suit(t.cards[0]),st);assert.notEqual(R.suit(t.cards[1]),st);counts.voidWitnesses++;
      }
    }
    if(s.phase==="end")break;
    const legal=R.legal(s.hands[s.turn],s.lead[0]);
    R.act(s,s.phase==="play"?legal[Math.floor(rng()*legal.length)]:"next");
  }
}
assert(counts.earlyAmbiguous>0 && counts.voidWitnesses>0);
console.log(JSON.stringify(counts,null,2));
