import {tables} from './tables.mjs';
import {legal,apply,other} from './engine.mjs';
export function fresh(id='compact',mode='local') {
  return {format:'chamber-arrows/1',id,mode,history:[],cursor:0};
}
export function validate(input) {
  if (!input || input.format !== 'chamber-arrows/1' || !Object.hasOwn(tables,input.id) ||
      !['local','bot'].includes(input.mode) || !Array.isArray(input.history) ||
      !Number.isInteger(input.cursor) || input.cursor<0 || input.cursor>input.history.length) throw Error('棋谱格式或游标无效。');
  let board=tables[input.id].board, side='W';
  if(input.history.length > board.length) throw Error('棋谱超出棋盘容量。');
  for (const [i,m] of input.history.entries()) {
    if(!legal(board,side,m)) throw Error('第 '+(i+1)+' 手含非法走法。');
    board=apply(board,m);side=other(side);
  }
  return {...fresh(input.id,input.mode), history:input.history.map(m=>m.slice()), cursor:input.cursor};
}
export function position(state) {
  let board=tables[state.id].board, side='W';
  for(let i=0;i<state.cursor;i++) {board=apply(board,state.history[i]);side=other(side);}
  return {board,side};
}
