import fs from 'node:fs';
import {coord,describe,live,replay} from './engine.mjs';
const levels=JSON.parse(fs.readFileSync(new URL('./levels.json',import.meta.url)));
try{
  const [course,input,...extra]=process.argv.slice(2);
  if(extra.length||!['1','2','3'].includes(course)) throw Error('用法: node replay.mjs <1|2|3> [动作数组.json]');
  const i=Number(course)-1;
  const moves=input?JSON.parse(fs.readFileSync(input,'utf8')):JSON.parse(fs.readFileSync(new URL('./demo/solutions.json',import.meta.url)))[i];
  const states=replay(levels[i],moves);
  for(const [n,s] of states.entries()){
    const row={index:n,label:n?describe(moves[n-1],states[n-1]):'开局',positions:s.balls.map(coord),status:['B',...[1,2,3].map(j=>s.phase==='croquet'&&s.target===j?'awaitingCroquet':live(s,j)?'live':'dead')],hoops:s.score,strokeCount:s.strokes,continuation:s.strokes===0?0:s.credit,phase:s.phase,reason:s.reason};
    console.log(JSON.stringify(row));
  }
}catch(err){console.error(err.message);process.exitCode=1;}
