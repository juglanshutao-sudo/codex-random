import fs from 'node:fs';
import {fresh, play, legal, record, analysis, threats, winningCells} from '../engine.mjs';
let seed=90432;
function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
function save(name,actions,mode='duo'){fs.writeFileSync(new URL('../fixtures/'+name+'.json',import.meta.url),JSON.stringify(record(mode,actions),null,2)+'\n')}
save('gold-line',[0,0,2,1,4,2,6,3]);
save('red-line',[9,4,1,0,3,1,5,2,7,3]);
let draw=false, trap=false;
for(let game=0; game<2000 && !(draw && trap);game++){
  let s=fresh();const actions=[];
  while(s.phase!=='end'){
    const safe=legal(s).filter(a=>play(s,a).phase!=='end'||play(s,a).winner===null);
    if(!safe.length)break;
    if(!trap && s.phase==='give' && s.pool.length===4 && s.actor===0){
      const immediate=threats(s.board);
      const choices=analysis(s).choices;
      if(choices.some(c=>c.score>0) && choices.some(c=>c.score<0&&!winningCells(immediate,c.action).length)){
        save('four-gifts',actions,'solo');trap=true;
      }
    }
    const action=safe[Math.floor(random()*safe.length)];
    actions.push(action);s=play(s,action);
  }
  if(!draw && s.phase==='end' && s.winner===null){save('full-draw',actions);draw=true;}
}
if(!draw||!trap)throw Error('missing fixture '+[draw,trap]);
