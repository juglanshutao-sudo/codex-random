import {setup,square,label,opening,allMoves,movesFrom,apply,counts,signature} from './rules.mjs';
export const studies=[
 {name:'绕过灯塔',hint:'让 B3 的蓝子沿内环，绕一弧吃下 D2。',blue:'B3 A6 E5 F4',red:'D2 A1 F6 D4',from:'B3',to:'D2',arcs:1},
 {name:'深水航道',hint:'让 C2 的蓝子沿外环绕一弧，靠岸 E3。',blue:'C2 B5 F5 A4',red:'E3 A1 E2 B6',from:'C2',to:'E3',arcs:1},
 {name:'双弯入港',hint:'从 A2 绕过两段圆弧，抵达 D5。比较顺行与逆行的去向。',blue:'A2 F6 D4',red:'D5 A6 D3',from:'A2',to:'D5',arcs:2}
];
export function initial(mode,level) {
  if(mode==='study') {const p=studies[level]; return setup(p.blue,p.red);}
  return opening();
}
export function fresh(mode='study',level=0) {
  return {version:1,mode,level,history:[],agreed:false};
}
export function frames(game) {
  const out=[{board:initial(game.mode,game.level),side:1,last:null}];
  for(const id of game.history) {
    const prev=out.at(-1);
    const source=typeof id==='string'&&id.length<200?Number(id.split('/',1)[0]):-1;
    const next=Number.isInteger(source)&&prev.board[source]===prev.side&&movesFrom(prev.board,source).find(m=>signature(m)===id);
    if(!next) throw Error('棋谱含非法着法');
    out.push({board:apply(prev.board,next),side:-prev.side,last:next});
  }
  return out;
}
export function solved(level,move) {
  const p=studies[level]; return move?.from===square(p.from)&&move.to===square(p.to)&&move.arcs===p.arcs&&move.rail===(level===1?2:1);
}
export function outcome(game,frame) {
  if(game.mode==='study') return solved(game.level,frame.last)?'解题成功':'';
  const [a,b]=counts(frame.board);
  if(!a||!b) return a?'海蓝方胜':'朱红方胜';
  if(game.agreed||!allMoves(frame.board,frame.side).length) return a===b?'和局':a>b?'海蓝方子多，胜':'朱红方子多，胜';
  return '';
}
export function readSave(text) {
  const game=JSON.parse(text);
  if(game?.version!==1||!['study','local','cpu'].includes(game.mode)||!Number.isInteger(game.level)||!studies[game.level]||!Array.isArray(game.history)||game.history.length>6000||typeof game.agreed!=='boolean') throw Error('棋谱格式无效');
  if(game.mode!=='study'&&game.level!==0||game.mode==='study'&&game.agreed)throw Error('玩法与局面状态不一致。');
  const seq=frames(game);
  if(game.mode==='study' && (game.history.length>1||game.history.length&&!solved(game.level,seq.at(-1).last))) throw Error('残局记录无效');
  return {version:1,mode:game.mode,level:game.level,history:game.history,agreed:game.agreed};
}
function evaluation(board,side) {
  const [a,b]=counts(board); if(!a||!b) return (a?1:-1)*side*10000;
  const positional=board.reduce((sum,p,i)=>sum+p*(i%6>0&&i%6<5&&i>5&&i<30?3:0),0);
  return side*((a-b)*100+positional);
}
export function computer(board,side) {
  let best=null,bestVal=-Infinity;
  for(const m of allMoves(board,side)) {
    const next=apply(board,m), replies=allMoves(next,-side);
    let val=evaluation(next,side);
    if(replies.length) {
      val=Infinity;
      for(const reply of replies) {
        val=Math.min(val,evaluation(apply(next,reply),side));
        if(val<=bestVal) break;
      }
    }
    if(val>bestVal) {bestVal=val;best=m;}
  }
  return best;
}
export const description = m => label(m.from)+(m.arcs?' × ':' → ')+label(m.to)+(m.arcs?' · '+m.arcs+' 弧':'');
