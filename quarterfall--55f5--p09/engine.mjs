export const N = 6;
export const directions = ['Down', 'Left', 'Up', 'Right'];
export const arrows = ['↓', '←', '↑', '→'];
export const side = token => token % 2 ? 1 : 2;
export const initial = () => ({board:Array(N*N).fill(0), gravity:0, count:0, outcome:null});
const lanes = Array.from({length:4}, (_, g) => Array.from({length:N}, (_, lane) =>
  Array.from({length:N}, (_, step) => [(N-1-step)*N+lane, lane*N+step, step*N+lane, lane*N+N-1-step][g])));
export function settle(board, gravity) {
  const result = Array(N*N).fill(0);
  for (const line of lanes[gravity]) {
    const pieces = line.map(index => board[index]).filter(Boolean);
    pieces.forEach((token,i) => result[line[i]]=token);
  }
  return result;
}
export function landing(board, gravity, lane) {
  if (!Number.isInteger(lane) || lane<0 || lane>=N) return undefined;
  return lanes[gravity][lane].find(index => !board[index]);
}
export const windows = [];
for(let row=0;row<N;row++) for(let col=0;col<N;col++) {
  for(const [dy,dx] of [[0,1],[1,0],[1,1],[1,-1]]) {
    if(row+3*dy>=N || col+3*dx>=N || col+3*dx<0) continue;
    windows.push(Array.from({length:4},(_,i)=>(row+i*dy)*N+col+i*dx));
  }
}
export function adjudicate(board, phase) {
  const lines = windows.filter(line => board[line[0]] && line.every(i=>board[i] && side(board[i])===side(board[line[0]])));
  const winners = [...new Set(lines.map(line=>side(board[line[0]])))];
  if(winners.length) return {winner:winners.length===1?winners[0]:0,reason:winners.length===1?'four':'double',phase,lines};
  if(board.every(Boolean)) return {winner:0,reason:'full',phase,lines:[]};
  return null;
}
export function advance(state, lane) {
  if(state.outcome) throw Error('The match is complete.');
  const at=landing(state.board,state.gravity,lane);
  if(at===undefined) throw Error('That lane is full or outside the board.');
  const count=state.count+1;
  const dropped=state.board.slice();
  dropped[at]=count;
  const dropWin=adjudicate(dropped,'drop');
  if(dropWin?.reason==='four' || dropWin?.reason==='double')
    return {board:dropped,dropped,gravity:state.gravity,count,outcome:dropWin,lane};
  const gravity=(state.gravity+1)%4;
  const board=settle(dropped,gravity);
  return {board,dropped,gravity,count,outcome:adjudicate(board,'tilt'),lane};
}
