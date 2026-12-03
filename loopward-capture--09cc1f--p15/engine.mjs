// Row zero is the top of the displayed board (rank 6).
export const sideName = {J:'青方', R:'朱方'};
export const opposite = s => s === 'J' ? 'R' : 'J';
export const directions = [[0,-1],[1,0],[0,1],[-1,0]];
export const sq = (x,y) => y * 6 + x;
export const xy = n => [n % 6, Math.floor(n/6)];
export const label = n => 'ABCDEF'[n%6] + (6-Math.floor(n/6));
export const index = s => sq('ABCDEF'.indexOf(s[0]),6-Number(s[1]));
export const dirName = ['北','东','南','西'];
const inside = n => n >= 0 && n < 6;

export function edge(n,d) {
  const [x,y] = xy(n), [dx,dy] = directions[d];
  if (inside(x+dx) && inside(y+dy)) return {to:sq(x+dx,y+dy), d};
  const lane = dx ? y : x;
  if (lane === 0 || lane === 5) return null;
  const near = lane < 3 ? 0 : 5;
  const radius = Math.abs(lane-near);
  const cx = dx ? x : near, cy = dy ? y : near;
  const to = dx ? sq(cx + (cx ? -radius : radius),cy) : sq(cx,cy + (cy ? -radius : radius));
  const next = dx ? (cy ? 0 : 2) : (cx ? 3 : 1);
  const sweep = (-(y-cy)*dx + (x-cx)*dy) > 0 ? 1 : 0;
  return {to,d:next,arc:{radius,sweep,corner:(cy?'S':'N')+(cx?'E':'W')}};
}
const network = Array.from({length:36},(_,i)=>directions.map((_,d)=>edge(i,d)));

export function trace(board,from,dir) {
  const side = board[from];
  if (!side) return null;
  let n=from, d=dir, loops=0;
  const seen = new Set(), path=[];
  while (true) {
    const key = n*8+d*2+Number(loops>0);
    if (seen.has(key)) return null;
    seen.add(key);
    const link = network[n][d];
    if (!link) return null;
    path.push(link);
    if (link.arc) loops++;
    n = link.to;
    d = link.d;
    if (n!==from && board[n]) {
      return board[n]!==side && loops ? {from,to:n,dir,loops,path} : null;
    }
  }
}

export function movesFrom(board,from) {
  if (!board[from]) return [];
  const [x,y]=xy(from), moves=[];
  for (let dy=-1;dy<=1;dy++) for (let dx=-1;dx<=1;dx++) {
    if (!(dx||dy) || !inside(x+dx) || !inside(y+dy)) continue;
    const to=sq(x+dx,y+dy);
    if (!board[to]) moves.push({from,to,dir:-1,loops:0,path:[{to}]});
  }
  for (let d=0;d<4;d++) {
    const m=trace(board,from,d);
    if (m) moves.push(m);
  }
  return moves;
}

export function allMoves(board,side) {
  const out=[];
  board.forEach((p,n)=>{if(p===side) out.push(...movesFrom(board,n))});
  return out;
}
export function apply(board,m) {
  const next=board.slice();
  next[m.to]=next[m.from];
  next[m.from]=null;
  return next;
}
export function diagram(jade,red) {
  const b=Array(36).fill(null);
  for(const s of jade.split(' ').filter(Boolean)) b[index(s)]='J';
  for(const s of red.split(' ').filter(Boolean)) b[index(s)]='R';
  return b;
}
