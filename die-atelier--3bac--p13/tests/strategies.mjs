import {current,options,act,start,FACES,chance,LIMIT,seals,tally,encode} from '../game.mjs';
import {pathToFileURL} from 'node:url';

const predictions=new Map();
function odds(faces,b,g,n) {
  const key=faces.slice().sort().join(',')+':'+[b,g,n];
  if(!predictions.has(key)) predictions.set(key,chance(faces,b,g,n));
  return predictions.get(key);
}
// Policies know the public die, manifest and cast. No policy reads future cast slots.
export function decision(s,style){
  if(s.phase==='ready')return ['roll'];
  if(s.phase==='choose'){
    const left=LIMIT-s.rolls,b=current(s).b-s.given.b,g=current(s).g-s.given.g;
    let best=['melt'],rating=-1;
    for(const i of [0,1]) for(const m of options(s,i)){
      const supply=Math.min(FACES[s.faces[s.pair[i]]][m],m==='b'?b:g);
      const B=b-(m==='b'?supply:0),G=g-(m==='g'?supply:0);
      const value=odds(s.faces,B,G,left)*100+supply/10+Math.max(B,G)*-.001;
      if(value>rating){rating=value;best=['give',i,m];}
    }
    return best;
  }
  if(s.phase==='shop'){
    if(style==='stock'||s.shims<2)return ['hold'];
    const next=s.orders[s.round+1],menu=style==='adapt'?['bb','gg','p']:[style];
    let score=odds(s.faces,next.b,next.g,LIMIT),best=['hold'];
    for(let i=0;i<6;i++)for(const f of menu){
      if(f===s.faces[i])continue;
      const faces=s.faces.slice();faces[i]=f;
      const p=odds(faces,next.b,next.g,LIMIT);
      if(p>score+1e-12){score=p;best=['fit',i,f];}
    }
    return best;
  }
  throw Error('Policy called after the end.');
}
export function run(seed,style){
  let s=start(seed);
  while(s.phase!=='end')s=act(s,decision(s,style));
  return s;
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  if(process.argv[2]==='example'){console.log(encode(run(process.argv[3]||'NORTH-17',process.argv[4]||'adapt')));}
  else {
    const count=Number(process.argv[2]||256);
    const rows=[];
    for(const style of ['stock','bb','gg','p','adapt']) {
      let wins=0,wax=0,score=0;
      for(let i=0;i<count;i++){
        const s=run('PANEL-'+i,style);
        wins+=Number(seals(s)>=3);wax+=seals(s);score+=tally(s);
      }
      rows.push([style,wins,count,(wax/count).toFixed(3),(score/count).toFixed(3)].join(','));
    }
    console.log(['policy,charters,runs,mean_seals,mean_points',...rows].join('\n'));
  }
}
