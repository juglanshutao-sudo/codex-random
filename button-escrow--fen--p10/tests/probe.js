'use strict';
const G = require('../engine.js');
// The original prototype drew its next lot immediately after the raise color.
function initialDeal(seed) {
  let x=seed;
  const draw=n=>{x=(Math.imul(1664525,x)+1013904223)>>>0; return Math.floor(x/4294967296*n);};
  return Array.from({length:7},(_,i)=>{
    const base=[0,0,0,0];
    for(let j=0;j<2+i%3;j++) base[draw(3)]++;
    return {base,spool:draw(3),fee:0};
  });
}
const initial=process.argv.includes('--initial');
const feeControl=process.argv.includes('--no-fees');
const results = {deals:256, playerWins:0, rivalWins:0, ties:0, take:0, pass:0, forcedTakes:0, longest:0};
for (let seed=1;seed<=results.deals;seed++) {
  const deal=initial?initialDeal(seed):G.makeDeal(seed);
  if(feeControl) for(const lot of deal) lot.fee=0;
  const ai=G.analyst(deal);
  let s=G.start(), turns=0;
  while(s.lot<G.lotCount) {
    const move=ai.pick(s);
    results[move]++;
    if (!s.stock[s.turn]) results.forcedTakes++;
    s=G.apply(deal,s,move);
    turns++;
  }
  results[s.scores[0]>s.scores[1]?'playerWins':s.scores[0]<s.scores[1]?'rivalWins':'ties']++;
  results.longest=Math.max(results.longest,turns);
}
console.log(JSON.stringify(results,null,2));
if (!initial && !feeControl && (!results.pass || !results.forcedTakes || !results.playerWins || !results.rivalWins || results.longest>13)) process.exitCode=1;
