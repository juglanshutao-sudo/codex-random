const OFFSETS = [[1,0],[-1,0],[0,-1],[0,1],[1,-1],[-1,1]];
const MATERIALS = ['plate','anchor'];

export function neighbors(index, size) {
  const q = index % size;
  const r = Math.floor(index / size);
  return OFFSETS.map(([dq, dr]) => [q+dq,r+dr])
    .filter(([x,y]) => x>=0 && x<size && y>=0 && y<size)
    .map(([x,y]) => y*size+x);
}

function atEdge(index, size, side, end) {
  const coordinate = side === 0 ? index % size : Math.floor(index / size);
  return coordinate === (end ? size - 1 : 0);
}

export function supported(board, size, index) {
  const piece = board[index];
  return !!piece && (piece.material === 'anchor' ||
    neighbors(index,size).some(i => board[i]?.side === piece.side && board[i].material === 'anchor'));
}

export function winningPath(board, size, side) {
  const next = [];
  const parent = new Map();
  for (let i=0;i<board.length;i++) {
    if (atEdge(i,size,side,false) && board[i]?.side === side && supported(board,size,i)) {
      next.push(i);
      parent.set(i,-1);
    }
  }
  for (let head=0;head<next.length;head++) {
    const i = next[head];
    if (atEdge(i,size,side,true)) {
      const path = [];
      for (let j=i;j>=0;j=parent.get(j)) path.push(j);
      return path.reverse();
    }
    for (const j of neighbors(i,size)) {
      if (parent.has(j) || board[j]?.side !== side || !supported(board,size,j)) continue;
      parent.set(j,i);
      next.push(j);
    }
  }
  return [];
}

export function newGame(size=5) {
  if (![5,7].includes(size)) throw new Error('Board size must be 5 or 7.');
  return {version:1,size,turns:[],outcome:null};
}

function put(board, side, pair) {
  const copy = board.slice();
  for (let i=0;i<pair.length;i++) copy[pair[i]] = {side,material:MATERIALS[i]};
  return copy;
}

export function boardAt(game, turn=game.turns.length) {
  return game.turns.slice(0,turn).reduce((board,pair,i) => put(board,i%2,pair),Array(game.size**2).fill(null));
}

export function play(game, pair) {
  if (game.outcome) throw new Error('This match is finished.');
  const board = boardAt(game);
  const free = board.filter(x => x === null).length;
  if (!Array.isArray(pair) || pair.length !== Math.min(free,2) || new Set(pair).size !== pair.length) {
    throw new Error('Choose the required number of distinct sites.');
  }
  if (pair.some(i => !Number.isInteger(i) || i<0 || i>=board.length || board[i])) {
    throw new Error('A site is outside the board or occupied.');
  }
  const side = game.turns.length%2;
  const path = winningPath(put(board,side,pair),game.size,side);
  return {...game,turns:[...game.turns,pair.slice()],
    outcome:path.length ? {winner:side,path} : free===pair.length ? {winner:null,path:[]} : null};
}

export function replay(game, turns) {
  return game.turns.slice(0,turns).reduce(play,newGame(game.size));
}

export function decode(text) {
  const record = JSON.parse(text);
  const game = newGame(record?.size);
  if (record.version!==1 || !Array.isArray(record.turns) || record.turns.length>Math.ceil(game.size**2/2)) {
    throw new Error('Unsupported match record.');
  }
  return record.turns.reduce(play,game);
}

function connectionCost(board,size,side) {
  const cost = board.map((piece,i) => piece === null ? 2 :
    piece.side !== side ? board.length*4 : supported(board,size,i) ? 0 : 1);
  const active = new Set();
  const distance = cost.map((c,i) => {
    if (!atEdge(i,size,side,false)) return Infinity;
    active.add(i);
    return c;
  });
  while (active.size) {
    let current;
    for (const node of active) {
      if (current===undefined || distance[node]<distance[current]) current=node;
    }
    active.delete(current);
    if (atEdge(current,size,side,true)) return distance[current];
    for (const node of neighbors(current,size)) {
      const next = distance[current] + cost[node];
      if (next>=distance[node]) continue;
      distance[node] = next;
      active.add(node);
    }
  }
  return Infinity;
}

export function chooseTurn(game) {
  if (game.outcome) throw new Error('This match is finished.');
  const board = boardAt(game);
  const side = game.turns.length%2;
  const free = board.flatMap((piece,i) => piece===null ? [i] : []);
  if (free.length===1) return free;
  let best;
  let bestScore = -Infinity;
  for (const plate of free) {
    for (const anchor of free) {
      if (plate===anchor) continue;
      const next = put(board,side,[plate,anchor]);
      if (winningPath(next,game.size,side).length) return [plate,anchor];
      const own = connectionCost(next,game.size,side);
      const rival = connectionCost(next,game.size,1-side);
      const teamwork = supported(next,game.size,plate) ? .18 : 0;
      const score = 1.08 * Math.min(rival,game.size*4) - 1.4 * Math.min(own,game.size*4) + teamwork;
      if (score>bestScore) {
        best = [plate,anchor];
        bestScore = score;
      }
    }
  }
  return best;
}
