/* The navigator receives only its observation; no deal seed or hidden cards. */
(function(root){
  "use strict";
  const R = typeof module === "object" ? require("./engine.js") : root.Undertow;
  function voids(o) {
    const result=new Map();
    const tricks=o.history.filter(t=>t.tide===o.tide);
    tricks.forEach((t,i)=>{
      const led=R.suit(t.cards[0]);
      if(t.leader===o.player && led!==R.suit(t.cards[1]) && !result.has(led)) result.set(led,i+1);
    });
    return result;
  }
  function possible(o) {
    const known=new Set([...o.hand,...o.lead,...o.history.flatMap(t=>t.cards)]);
    const excluded=voids(o);
    return R.deck.filter(c=>!known.has(c) && !excluded.has(R.suit(c)));
  }
  function notebook(o) {
    const played=new Set(o.history.flatMap(t=>t.cards));
    const candidates=new Set(possible(o));
    const exact=candidates.size===o.count;
    const cards=R.deck.map(c=>{
      if(o.hand.includes(c)) return "mine";
      if(played.has(c)) return "played";
      if(o.lead.includes(c)) return "table";
      if(!o.count || !candidates.has(c)) return "stock";
      return exact ? "opponent" : "possible";
    });
    return {cards,voids:[...voids(o)],count:o.count,possible:cards.filter(x=>x==="possible").length};
  }
  function choose(o) {
    const choices=R.legal(o.hand,o.lead[0]);
    if (!choices.length) throw Error("没有可出的牌");
    if (choices.length===1) return choices[0];
    const rng=R.random(R.hash(JSON.stringify(o)));
    const pool=possible(o);
    if(pool.length<o.count) throw Error("公开牌史矛盾");
    const totals=choices.map(()=>0);
    for(let i=0;i<64;i++) {
      const enemy=R.shuffled(pool,rng).slice(0,o.count);
      const targets=[0,1,2].filter(s=>s!==o.contract);
      const target=targets[Math.floor(rng()*targets.length)];
      const trialSeed=Math.floor(rng()*4294967296);
      for(const [k,first] of choices.entries()) {
        const hands=[o.hand.slice(),enemy.slice()];
        const contracts=[o.contract,target], trial=R.random(trialSeed);
        let lead=o.lead[0], p=0, firstMove=true;
        while(hands[p].length) {
          const allowed=R.legal(hands[p],lead);
          const card=firstMove?first:allowed[Math.floor(trial()*allowed.length)];
          firstMove=false;
          hands[p].splice(hands[p].indexOf(card),1);
          if(lead===undefined){lead=card; p=1-p;}
          else {
            p=R.winner(1-p,lead,card);
            const hits=Number(R.suit(lead)===contracts[p])+Number(R.suit(card)===contracts[p]);
            totals[k]+=(p===0?1:-1)*(1-2*hits);
            lead=undefined;
          }
        }
      }
    }
    return choices[totals.indexOf(Math.max(...totals))];
  }
  if(typeof module==="object" && module.exports) module.exports={choose,possible,notebook};
  else root.NavigatorAI={choose,possible,notebook};
})(globalThis);
