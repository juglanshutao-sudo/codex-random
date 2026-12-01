/* The navigator receives only its observation; no deal seed or hidden cards. */
(function(root){
  "use strict";
  const R = typeof module === "object" ? require("./engine.js") : root.Undertow;
  function possible(o) {
    const known=new Set([...o.hand,...o.lead,...o.history.flatMap(t=>t.cards)]);
    const voidSuits=new Set();
    for (const t of o.history) {
      if(t.tide===o.tide && t.leader===o.player && R.suit(t.cards[0])!==R.suit(t.cards[1]))
        voidSuits.add(R.suit(t.cards[0]));
    }
    return R.deck.filter(c=>!known.has(c) && !voidSuits.has(R.suit(c)));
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
  if(typeof module==="object" && module.exports) module.exports={choose,possible};
  else root.NavigatorAI={choose,possible};
})(globalThis);
