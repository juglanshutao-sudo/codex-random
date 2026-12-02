export const RULES = {slide:'Braid slide', commute:'Distant swap', cancel:'Cancel pair', insert:'Insert pair'};
export const same = (a,b) => a.length===b.length && a.every((x,i)=>x===b[i]);
export const moveSize = {slide:3, commute:2, cancel:2, insert:0};
export function validWord(level,word){
  return Array.isArray(word) && word.length<=level.max && word.every(x=>Number.isInteger(x)&&x!==0&&Math.abs(x)<level.strands);
}
export function moves(level,w,withInsert=true){
  const out=[];
  for(let at=0;at<w.length;at++){
    const [a,b,c]=w.slice(at,at+3);
    if(b===-a) out.push({rule:'cancel',at});
    if(b!==undefined && Math.abs(Math.abs(a)-Math.abs(b))>1) out.push({rule:'commute',at});
    if(a===c && Math.sign(a)===Math.sign(b) && Math.abs(a-b)===1) out.push({rule:'slide',at});
  }
  if(withInsert && level.insert && w.length+2<=level.max){
    for(let at=0;at<=w.length;at++){
      for(let g=1;g<level.strands;g++) for(const gen of [g,-g]) out.push({rule:'insert',at,gen});
    }
  }
  return out;
}
function rewrite(w,m){
  const i=m.at, a=w[i],b=w[i+1];
  const replace=m.rule==='insert'?[m.gen,-m.gen]:m.rule==='slide'?[b,a,b]:m.rule==='commute'?[b,a]:[];
  return [...w.slice(0,i),...replace,...w.slice(i+moveSize[m.rule])];
}
export function apply(level,w,m){
  if(!validWord(level,w) || !m || !Number.isInteger(m.at) || !Object.hasOwn(RULES,m.rule)) throw Error('Unknown word or move.');
  const legal=moves(level,w).some(x=>x.at===m.at && x.rule===m.rule && x.gen===m.gen);
  if(!legal) throw Error('Illegal '+RULES[m.rule]+' at crossing offset '+m.at+'.');
  return rewrite(w,m);
}
export function trace(level,history){
  if(!Array.isArray(history)||history.length>level.budget) throw Error('Path exceeds the move budget or is malformed.');
  const states=[level.start.slice()];
  for(const [i,m] of history.entries()){
    if(same(states.at(-1),level.target)) throw Error('Path continues after reaching the berth.');
    try {states.push(apply(level,states.at(-1),m));}
    catch(e){throw Error('Step '+(i+1)+': '+e.message);}
  }
  return states;
}
export function solve(level,start=level.start,limit=level.budget,cap=150000){
  const first=start.join(','), goal=level.target.join(',');
  const seen=new Map([[first,null]]), q=[{w:start,key:first,depth:0}];
  for(let j=0;j<q.length;j++){
    const {w,key,depth}=q[j];
    if(key===goal){
      const path=[];
      let s=key;
      while(seen.get(s)){const [prev,m]=seen.get(s); path.push(m); s=prev;}
      return {path:path.reverse(),examined:j+1,status:'found'};
    }
    if(depth===limit) continue;
    for(const m of moves(level,w)){
      const next=rewrite(w,m), k=next.join(',');
      if(!seen.has(k)){
        if(seen.size>=cap) return {path:null,examined:j+1,status:'cap'};
        seen.set(k,[key,m]); q.push({w:next,key:k,depth:depth+1});
      }
    }
  }
  return {path:null,examined:q.length,status:'exhausted'};
}
export function makeCert(level,path){
  const states=trace(level,path);
  return {format:'braid-ferry/1',level:level.id,states,moves:path};
}
export function verifyCert(levels,doc){
  if(!doc || doc.format!=='braid-ferry/1') throw Error('Unrecognized certificate format.');
  const level=levels.find(l=>l.id===doc.level);
  if(!level) throw Error('Unknown crossing.');
  const states=trace(level,doc.moves);
  if(!Array.isArray(doc.states)||doc.states.length!==states.length ||
     !states.every((w,i)=>validWord(level,doc.states[i])&&same(w,doc.states[i]))) throw Error('Recorded braid differs from the replay.');
  if(!same(states.at(-1),level.target)) throw Error('The final braid does not match the target.');
  return {level,states,path:doc.moves};
}
