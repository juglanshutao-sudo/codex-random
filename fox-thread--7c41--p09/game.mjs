import {allowed,empty} from './engine.mjs';
export const newGame=()=>({actions:[],cursor:0});
export function playable(p,arc,colour) {
  return Number.isInteger(arc) && arc>=0 && arc<p.model.count &&
    Number.isInteger(colour) && colour>=-1 && colour<=2 &&
    !p.clues.some(q=>q.arc===arc && q.kind==='is');
}
export function reconstruct(p,game,cursor=game.cursor) {
  const v=empty(p.model,p.clues);
  for(const {arc,colour} of game.actions.slice(0,cursor)) v[arc]=colour;
  return v;
}
export function play(p,game,arc,colour){
  if(!playable(p,arc,colour) || reconstruct(p,game)[arc]===colour) return game;
  const actions=[...game.actions.slice(0,game.cursor),{arc,colour}];
  return {actions,cursor:actions.length};
}
export function restore(raw,plates) {
  const fallback=()=>({plate:0,games:plates.map(newGame)});
  try {
    const s=JSON.parse(raw);
    if(s?.version!==1 || !Number.isInteger(s.plate) || s.plate<0 || s.plate>=plates.length || !Array.isArray(s.games) || s.games.length!==plates.length) return fallback();
    const games=s.games.map((g,i)=>{
      if(!g || !Array.isArray(g.actions) || !Number.isInteger(g.cursor) || g.cursor<0 ||
         g.cursor>g.actions.length || !g.actions.every(a=>a && playable(plates[i],a.arc,a.colour))) return newGame();
      return {cursor:g.cursor,actions:g.actions.map(({arc,colour})=>({arc,colour}))};
    });
    return {plate:s.plate,games};
  }catch{return fallback();}
}
