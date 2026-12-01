'use strict';
const G = require('../engine.js');
const results = {deals:256, playerWins:0, rivalWins:0, ties:0, take:0, pass:0, forcedTakes:0, longest:0};
for (let seed=1;seed<=results.deals;seed++) {
  const deal=G.makeDeal(seed), ai=G.analyst(deal);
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
if (!results.pass || !results.forcedTakes || !results.playerWins || !results.rivalWins || results.longest>13) process.exitCode=1;
