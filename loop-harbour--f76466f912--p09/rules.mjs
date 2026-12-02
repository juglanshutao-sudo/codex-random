export const SIZE = 6;
const idx = (x, y) => y * 6 + x;
export const label = n => 'ABCDEF'[n % 6] + (Math.floor(n/6) + 1);
export const square = s => idx('ABCDEF'.indexOf(s[0]), Number(s[1])-1);
export function setup(blue, red) {
  const board = Array(36).fill(0);
  for (const [pieces,side] of [[blue,1],[red,-1]]) for (const s of pieces.split(' ').filter(Boolean)) board[square(s)] = side;
  return board;
}
export const opening = () => Array.from({length:36}, (_,n)=>n<12?-1:n>=24?1:0);
const ring = depth => [
  ...Array.from({length:6},(_,i)=>idx(i,depth)),
  ...Array.from({length:6},(_,i)=>idx(5-depth,i)),
  ...Array.from({length:6},(_,i)=>idx(5-i,5-depth)),
  ...Array.from({length:6},(_,i)=>idx(depth,5-i))
];
const rails = [ring(1),ring(2)];
export function movesFrom(board, from) {
  const side = board[from];
  if (!side) return [];
  const result = [];
  for (let y=Math.max(0,Math.floor(from/6)-1);y<=Math.min(5,Math.floor(from/6)+1);y++) {
    for (let x=Math.max(0,from%6-1);x<=Math.min(5,from%6+1);x++) {
      const to=idx(x,y);
      if (!board[to]) result.push({from,to,arcs:0,path:[from,to],edges:[0],rail:0});
    }
  }
  rails.forEach((track,level)=>{
    track.forEach((origin,start)=>{
      if(origin!==from) return;
      for(const dir of [-1,1]) {
        const path=[from], edges=[];
        let at=start, arcs=0;
        for(let step=1;step<track.length;step++) {
          const next=(at+dir+24)%24, n=track[next], arc=Math.floor(at/6)!==Math.floor(next/6);
          if(arc) arcs++;
          edges.push(arc?dir:0);
          path.push(n);
          if(n!==from && board[n]) {
            if(board[n]===-side && arcs) result.push({from,to:n,arcs,path,edges,rail:level+1});
            break;
          }
          at=next;
        }
      }
    });
  });
  return result;
}
export function allMoves(board, side) {
  return board.flatMap((piece,index)=>piece===side?movesFrom(board,index):[]);
}
export function apply(board, move) {
  const copy = board.slice();
  copy[move.to]=copy[move.from]; copy[move.from]=0;
  return copy;
}
export function counts(board) { return [board.filter(n=>n===1).length,board.filter(n=>n===-1).length]; }
export const signature = m => [m.from,m.to,m.rail,m.path.join('.')].join('/');
