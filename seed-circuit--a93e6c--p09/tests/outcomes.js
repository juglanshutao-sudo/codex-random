'use strict';
const E=require('../rules.js');
const cases={};
for(let sample=1;sample<2000 && Object.keys(cases).length<3;sample++){
  const rng=E.random(sample);
  let s=E.start(1),actions=[];
  while(s.turn<16){
    let m;
    if(s.turn%2===0){
      const actionsHere=E.moves(s);
      m=actionsHere[Math.floor(rng()*actionsHere.length)];
      actions.push([m.pit,m.slot]);
    } else m=E.bot(s);
    s=E.move(s,m.pit,m.slot);
  }
  const scores=[E.score(s,0),E.score(s,1)];
  const result=scores[0]>scores[1]?'win':scores[0]===scores[1]?'draw':'loss';
  if(!cases[result])cases[result]={sample,actions,scores,stock:s.stock,vp:s.vp};
}
if(Object.keys(cases).length!==3)throw Error('Missing one of W/D/L');
console.log(JSON.stringify(cases,null,2));
