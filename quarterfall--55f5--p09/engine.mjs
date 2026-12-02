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
const priority=[2,3,1,4,0,5];
export const legal=state=>state.outcome?[]:priority.filter(lane=>landing(state.board,state.gravity,lane)!==undefined);
const value=[0,1,6,32,1000];
function heuristic(board, player) {
  let score=0;
  for(const line of windows) {
    let mine=0, theirs=0;
    for(const pos of line) if(board[pos]) {
      if(side(board[pos])===player) mine++;
      else theirs++;
    }
    if(!theirs) score+=value[mine];
    if(!mine) score-=value[theirs];
  }
  return score;
}
function search(state, depth, root, lower, upper) {
  if(state.outcome) return state.outcome.winner ? (state.outcome.winner===root?1:-1)*(10000-state.count):0;
  if(!depth) return heuristic(state.board,root);
  const maximize=side(state.count+1)===root;
  let best=maximize?-Infinity:Infinity;
  for(const lane of legal(state)) {
    const score=search(advance(state,lane),depth-1,root,lower,upper);
    best=maximize?Math.max(best,score):Math.min(best,score);
    if(maximize) lower=Math.max(lower,best);
    else upper=Math.min(upper,best);
    if(upper<=lower) break;
  }
  return best;
}
export const depths={casual:1,club:2,expert:4};
export function choose(state,level='club') {
  let best=-Infinity,selection;
  for(const lane of legal(state)) {
    const score=search(advance(state,lane),(depths[level]??2)-1,side(state.count+1),best,Infinity);
    if(score>best){best=score;selection=lane;}
  }
  return selection;
}
export function replay(moves) {
  return moves.reduce((state,lane)=>advance(state,lane),initial());
}
export const encode=moves=>'QF1-'+moves.map(lane=>lane+1).join('');
export function decode(code) {
  if(typeof code!=='string' || !/^QF1-[1-6]{0,36}$/.test(code.trim()))
    throw Error('Use a QF1- replay code with lane numbers 1–6.');
  const moves=[...code.trim().slice(4)].map(c=>Number(c)-1);
  replay(moves);
  return moves;
}
