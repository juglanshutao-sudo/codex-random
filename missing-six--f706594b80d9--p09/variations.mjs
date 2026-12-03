import {alive,replay} from './rules.mjs';

export const format='missing-six-variation';
export function plain(data) {
  replay(data);
  return {version:1,layout:data.layout.map(row=>row.slice()),moves:data.moves.map(m=>m.slice()),pending:data.pending};
}
export function startVariation(data,fork) {
  const source=plain(data), states=replay(source);
  if(!Number.isInteger(fork)||fork<0||fork>=states.length||states[fork].winner)throw Error('分岔点必须是尚可行动的局面');
  const line=plain({...source,moves:source.moves.slice(0,fork),pending:null});
  return {kind:format,version:1,source,fork,line};
}
export function dieOrigin(source,ply,state) {
  if(state.winner)return {name:'终局',kind:'finished',face:null};
  if(alive(state.board,state.side).length===1)return {name:'本线独子免掷',kind:'solo',face:0};
  const original=source.moves[ply]?.[0];
  if(original>0)return {name:'原谱第 '+(ply+1)+' 手',kind:'source',face:original};
  if(ply===source.moves.length && source.pending>0)return {name:'原谱待走骰',kind:'pending',face:source.pending};
  return {name:original===0?'本线新骰（原谱免掷）':'本线新骰（原谱无骰）',kind:'new',face:null};
}
export function readVariation(data) {
  if(data?.kind!==format||data.version!==1)throw Error('变例格式不受支持');
  const {source,fork}=startVariation(data.source,data.fork),line=plain(data.line);
  if(line.moves.length<fork || JSON.stringify(line.layout)!==JSON.stringify(source.layout) ||
     JSON.stringify(line.moves.slice(0,fork))!==JSON.stringify(source.moves.slice(0,fork)))throw Error('两线的布阵或分岔前棋谱不一致');
  const states=replay(line);
  for(let i=fork;i<=line.moves.length;i++){
    const roll=i===line.moves.length?line.pending:line.moves[i][0];
    if(roll===null)continue;
    const {face}=dieOrigin(source,i,states[i]);
    if(face!==null&&face!==roll)throw Error('变例骰面与记录来源不一致');
  }
  return {kind:format,version:1,source,fork,line};
}
