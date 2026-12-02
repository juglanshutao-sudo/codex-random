import {apply,board,solution,weight} from './engine.mjs';
export const freshRun=()=>({pattern:0,moves:0,best:null,hints:0});
export function freshGame(){return {version:1,id:0,seed:1847,runs:Array.from({length:4},freshRun)};}
export function restore(raw){
  const v=JSON.parse(raw);
  if(v?.version!==1||!Array.isArray(v.runs)||v.runs.length!==4) throw Error('Invalid archive');
  if(!Number.isInteger(v.seed)) throw Error('Invalid seed');
  board(v.id,v.seed);
  v.runs.forEach((r,id)=>{
    const b=board(id,v.seed), limit=2**(b.n*b.n);
    if(!r||!Number.isSafeInteger(r.moves)||r.moves<0||!Number.isSafeInteger(r.hints)||r.hints<0||
       !Number.isInteger(r.pattern)||r.pattern<0||r.pattern>=limit||
       weight(r.pattern)>r.moves||(r.moves-weight(r.pattern))%2!==0||
       !(r.best===null||(Number.isSafeInteger(r.best)&&r.best>=weight(solution(b.columns,b.initial^b.target))))) throw Error('Invalid chart');
    if((b.initial^apply(b.columns,r.pattern))===b.target){
      r.best=Math.min(r.best??r.moves,r.moves);
    }
  });
  return v;
}
