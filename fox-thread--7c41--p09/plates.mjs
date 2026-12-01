import {braid} from './engine.mjs';
const is=(arc,colour)=>({arc,colour,kind:'is'});
const no=(arc,colour)=>({arc,colour,kind:'no'});
export const plates=[
  ['The trefoil','First knot',2,[1,1,1],[is(0,0),no(1,2)]],
  ['The long loop','Repeated arc',3,[1,1,1,2],[is(0,0),no(1,1)]],
  ['Mirror splice','Signed crossings',3,[1,1,1,-2,-2,-2],[is(0,0),no(1,1),no(2,1),no(3,0),no(5,2)]],
  ['The ninefold','Compound knot',4,[1,1,1,2,2,2,-3,-3,-3],[is(0,0),no(1,1),no(4,0),no(2,1),no(6,2),no(3,1),no(8,1)]],
].map(([title,theme,n,w,clues])=>({title,theme,clues,model:braid(n,w)}));
