/* The portable model also runs in Node for the exhaustive oracle. */
(function (target) {
  'use strict';
  const W = 7, H = 7, LIMIT = 12;
  const WALL = -1, OPEN = 0, RED = 1, BLUE = 2;
  const plan = ['...#...', '.r.#...', '...#...', '#.###.#', '...#...', '...#.b.', '...#...'];
  const initial = () => [...plan.join('')].map(c => ({'.':OPEN,'#':WALL,r:RED,b:BLUE})[c]);
  const directions = [[1,0],[0,1],[-1,0],[0,-1]];
  const label = (index, w = W) => String.fromCharCode(65 + index % w) + (Math.floor(index / w) + 1);
  const player = ply => ply % 2 + 1;

  function walk(index, dx, dy, w, h) {
    const x = index % w + dx, y = Math.floor(index / w) + dy;
    return x >= 0 && x < w && y >= 0 && y < h ? x + y * w : -1;
  }
  function rays(board, i, w = W, h = H) {
    return directions.map(([dx,dy]) => {
      const cells = [];
      let next = walk(i,dx,dy,w,h);
      while (next >= 0 && board[next] === OPEN) {
        cells.push(next);
        next = walk(next,dx,dy,w,h);
      }
      return cells;
    });
  }
  function audit(board, w = W, h = H) {
    const votes = board.map(() => [0,0,0]);
    const regionAt = board.map(() => -1);
    const regions = [], score = [0,0,0], totals = [0,0,0];
    board.forEach((side,i) => {
      if (side <= 0) return;
      for (const ray of rays(board,i,w,h)) for (const cell of ray) {
        votes[cell][side]++;
        totals[side]++;
      }
    });
    board.forEach((cell,start) => {
      if (cell !== OPEN || regionAt[start] >= 0) return;
      const id = regions.length, cells = [start], v = [0,0,0];
      regionAt[start] = id;
      for (let cursor = 0; cursor < cells.length; cursor++) {
        const i = cells[cursor];
        v[RED] += votes[i][RED];
        v[BLUE] += votes[i][BLUE];
        for (const [dx,dy] of directions) {
          const n = walk(i,dx,dy,w,h);
          if (n >= 0 && board[n] === OPEN && regionAt[n] < 0) {
            regionAt[n] = id;
            cells.push(n);
          }
        }
      }
      const winner = v[RED] === v[BLUE] ? OPEN : v[RED] > v[BLUE] ? RED : BLUE;
      score[winner] += cells.length;
      regions.push({id,cells,votes:v,winner});
    });
    return {score,votes,regions,regionAt,totals};
  }
  // Compare the surviving empty cells of the one district affected by a placement.
  function moveImpact(before, after, move) {
    const prior = before.regions[before.regionAt[move]];
    const descendants = new Set(), changed = [];
    for (const cell of prior.cells) {
      const id = after.regionAt[cell];
      if (id < 0) continue;
      descendants.add(id);
      if (after.regions[id].winner !== prior.winner) changed.push(cell);
    }
    return {prior, descendants:[...descendants].map(id=>after.regions[id]), changed};
  }
  function voteSources(board, audit, regionId, w = W, h = H) {
    const sources = [];
    board.forEach((side, origin) => {
      if (side <= 0) return;
      const cells = rays(board,origin,w,h).flat().filter(i=>audit.regionAt[i]===regionId);
      if (cells.length) sources.push({side,origin,cells});
    });
    return sources;
  }
  function position(moves, cursor = moves.length) {
    if (!Array.isArray(moves) || moves.length > LIMIT || !Number.isInteger(cursor) || cursor < 0 || cursor > moves.length)
      throw Error('棋谱长度无效');
    const board = initial();
    for (let p = 0; p < cursor; p++) {
      const i = moves[p];
      if (!Number.isInteger(i) || board[i] !== OPEN) throw Error('棋谱含非法落点');
      board[i] = player(p);
    }
    return board;
  }
  function evaluate(board, side, final) {
    const a = audit(board), opp = 3 - side;
    const territory = a.score[side] - a.score[opp];
    if (final) return territory;
    // A close majority in a large hall is more fragile than a firm lead.
    let stability = 0;
    for (const region of a.regions) {
      const margin = region.votes[side] - region.votes[opp];
      stability += region.cells.length * margin / (4 + Math.abs(margin));
    }
    return territory * 2 + stability * 3 + (a.totals[side] - a.totals[opp]) * .18;
  }
  function choose(board, ply) {
    if (ply < 0 || ply >= LIMIT) return -1;
    const side = player(ply), opp = 3 - side;
    const free = board.map((v,i) => v === OPEN ? i : -1).filter(i => i >= 0);
    let best = -Infinity, selected = -1;
    const trial = board.slice();
    for (const i of free) {
      trial[i] = side;
      let worst = Infinity;
      if (ply + 1 === LIMIT || free.length === 1) worst = evaluate(trial,side,true);
      else for (const j of free) {
        if (i === j) continue;
        trial[j] = opp;
        worst = Math.min(worst, evaluate(trial, side, ply + 2 === LIMIT));
        trial[j] = OPEN;
        if (worst <= best) break;
      }
      trial[i] = OPEN;
      if (worst > best) { best = worst; selected = i; }
    }
    return selected;
  }
  const api = {W,H,LIMIT,WALL,OPEN,RED,BLUE,initial,label,player,rays,audit,moveImpact,voteSources,position,choose};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else target.Quorum = api;
})(globalThis);
