import {initial,readSave} from './game.mjs';
import {label} from './rules.mjs';
const format='Loop Harbour / Surakarta';
const rules='single-capture-v1';
export const maxBytes=1024*1024;
export function exportGame(game) {
  return JSON.stringify({format,version:1,rules,origin:initial(game.mode,game.level),game},null,2)+'\n';
}
export function importGame(text) {
  if(typeof text!=='string'||new TextEncoder().encode(text).length>maxBytes)throw Error('文件超过 1 MiB。');
  let data;
  try{data=JSON.parse(text);}catch{throw Error('文件不是有效的 JSON。');}
  if(data?.format!==format||data.version!==1||data.rules!==rules)throw Error('需要回环渡口第 1 版单子规则棋谱。');
  const game=readSave(JSON.stringify(data.game??null));
  const origin=initial(game.mode,game.level);
  if(!Array.isArray(data.origin)||data.origin.length!==36||!origin.every((v,i)=>v===data.origin[i]))throw Error('起始棋位与该玩法不符。');
  return game;
}
// Straight consecutive edges form a leg. Each corner arc is a distinct leg, including consecutive arcs.
export function routeLegs(move) {
  const legs=[];
  for(let i=0;i<move.edges.length;i++) {
    const arc=move.edges[i]!==0;
    const last=legs.at(-1);
    if(!arc&&last&&!last.arc){last.end=i+1;continue;}
    legs.push({start:i,end:i+1,arc});
  }
  return legs.map(({start,end,arc})=>({start,end,arc,
    name:(arc?(move.rail===1?'绕内环':'绕外环'):'直行')+' '+label(move.path[start])+' → '+label(move.path[end]),
    move:{...move,from:move.path[start],to:move.path[end],path:move.path.slice(start,end+1),edges:move.edges.slice(start,end)}
  }));
}
