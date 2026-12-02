// Reproducible authoring search. Cooperative playouts yield reachable positions;
// a separate minimax certificate tests every defence to the chosen first move.
const e=require('../engine.js');
let seed=31983;
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296;}
const found={};
function forced(s,side,d) {
  const actions=e.moves(s), end=e.outcome(s,[],actions);
  if(end)return end.winner===side;
  if(!d)return false;
  const child=m=>forced(e.next(s,m),side,d-1);
  return s.turn===side?actions.some(child):actions.every(child);
}
for(let game=0;game<3000&&Object.keys(found).length<4;game++){
  let s=e.initial(), log=[],keys=[e.key(s)];
  for(let ply=0;ply<85;ply++){
    const actions=e.moves(s);
    if(e.outcome(s,keys,actions))break;
    if(ply>=28 && (s.turn===e.G || s.taken===4)){
      const winNow=actions.filter(m=>forced(e.next(s,m),s.turn,0));
      const name=s.turn===e.G?'lock':'leap';
      if(winNow.length===1&&actions.length>=3&&!found[name] && (name!=='lock'||s.placed===20))
        found[name]={prefix:log.slice(),answer:[winNow[0].from,winNow[0].to]};
      if(!winNow.length && s.placed===20 && s.turn===e.T && s.taken===4 && !(found.fork && found.branch)){
        const winning=actions.filter(m=>forced(e.next(s,m),e.T,2));
        if(winning.length===1){
          const fixture={prefix:log.slice(),answer:[winning[0].from,winning[0].to]};
          if(!found.fork) found.fork=fixture;
          if(!found.branch && actions.length>=3) found.branch=fixture;
        }
      }
    }
    const ranked=actions.map(m=>{
      const n=e.next(s,m),p=e.pressure(n);
      let score=p.walks*2+p.leaps*10-p.trapped*9+n.taken*24;
      if(s.turn===e.T){score=game%3===0?-score:score; if(s.taken>=4&&m.over>=0)score-=300;}
      else score=-score;
      return {m,score:score+rand()*(s.turn===e.T?100:20)};
    });
    ranked.sort((a,b)=>b.score-a.score);
    const m=ranked[0].m;
    log.push([m.from,m.to]);s=e.next(s,m);keys.push(e.key(s));
  }
}
if(Object.keys(found).length!==4)throw Error('Missing a study');
console.log(JSON.stringify(found));
