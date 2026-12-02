'use strict';
const G=require('../engine.js');
const assert=require('node:assert/strict');
const fixed=['vouch','challenge','coin','hand','inspect-hand'];
function decide(s,style,n,k){
  if(s.phase==='settled') return {type:'next'};
  const v=G.view(s,0);
  if(!v.last) {
    const bids=G.offers(null).filter(b=>b.q===2);
    bids.sort((a,b)=>G.odds(v.hand,4,b)-G.odds(v.hand,4,a));
    return {type:'bid',...bids[0]};
  }
  const p=G.odds(v.hand.concat(v.seen),4-v.seen.length,v.last);
  if(style==='inspect-hand' && v.seals && p>.2 && p<.8) return {type:'inspect'};
  const vouch=style==='vouch'||style==='coin'&&G.stream('baseline-'+k+'-'+n)()<.5 ||
    (style==='hand'||style==='inspect-hand')&&p>=.5;
  return {type:vouch?'vouch':'challenge'};
}
console.log('policy,level,player,seed_count,player_wins,rounds,inspections,correct_verdicts,verdicts');
for(const version of [1,2]) for(const level of G.levels) for(const style of fixed){
  let wins=0,rounds=0,inspections=0,correct=0,calls=0;
  for(let k=0;k<1000;k++){
    const s=G.create('bench-'+k,level,version);
    while(s.phase!=='end'){
      const a=decide(s,style,s.moves.length,k);
      G.move(s,a);
      if(a.type==='inspect') inspections++;
      if(a.type==='vouch'||a.type==='challenge'){calls++;correct+=s.round.result.loser===1;}
    }
    wins+=s.standing[0]>0;rounds+=s.round.number;
  }
  console.log([version,level,style,1000,wins,rounds,inspections,correct,calls].join(','));
  if(version===2&&['vouch','challenge'].includes(style)) assert(wins<800,'constant verdict should not dominate');
}
