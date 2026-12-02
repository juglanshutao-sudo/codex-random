const bit = i => 1 << i;
export function count(mask) {
  let n = 0;
  while (mask) { mask &= mask - 1; n++; }
  return n;
}
export const occupied = (mask, i) => Boolean(mask & bit(i));

export function parseBoard(text) {
  const rows = text.trim().split(/\r?\n/).map(s => s.trim());
  const width = rows[0].length;
  if (!width || width > 7 || rows.length > 7 || rows.some(r => r.length !== width || /[^#.o*@]/.test(r)))
    throw Error("Use equal-length rows, up to 7 × 7, with # . o * @ only.");
  const holes = [], at = new Map();
  let start = 0, target;
  for (const [y, row] of rows.entries()) for (const [x, c] of [...row].entries()) {
    if (c === '#') continue;
    const i = holes.length;
    if (i >= 22) throw Error("Use at most 22 holes.");
    at.set(x + ',' + y, i);
    holes.push({x, y, label: String.fromCharCode(65 + x) + (y + 1)});
    if (c === 'o' || c === '@') start |= bit(i);
    if (c === '*' || c === '@') {
      if (target !== undefined) throw Error("Mark exactly one finishing hole with * or @.");
      target = i;
    }
  }
  if (target === undefined || !start) throw Error("Include at least one marble and exactly one finishing hole.");
  const moves = [];
  for (const [from, h] of holes.entries()) for (const [dx,dy] of [[0,-1],[1,0],[0,1],[-1,0]]) {
    const over = at.get([h.x + dx, h.y + dy].join(','));
    const to = at.get([h.x + 2*dx, h.y + 2*dy].join(','));
    if (over === undefined || to === undefined) continue;
    const take = bit(from) | bit(over), flip = take | bit(to);
    moves.push({from,over,to,take,flip});
  }
  const basis = nullspace(moves.map(m=>m.flip),holes.length);
  return {width, height:rows.length, start,target,holes,moves,basis,rows};
}
export const legal = (state,m) => (state & m.flip) === m.take;
export const won = (state,target) => state === bit(target);
export function jump(state,m) {
  if (!legal(state,m)) throw Error("Illegal jump.");
  return state ^ m.flip;
}
// RREF of the jump-by-hole incidence matrix, with one kernel vector per free bit.
function nullspace(rows,n) {
  const a = [...new Set(rows)], pivots = [];
  for (let c = 0; c < n; c++) {
    const k = pivots.length;
    const p = a.findIndex((r,i) => i >= k && occupied(r,c));
    if (p === -1) continue;
    [a[k],a[p]] = [a[p],a[k]];
    for (let i=0; i<a.length; i++) if (i!==k && occupied(a[i],c)) a[i] ^= a[k];
    pivots.push(c);
  }
  const basis=[];
  for (let f=0;f<n;f++) if (!pivots.includes(f)) {
    let v=bit(f);
    pivots.forEach((c,i)=>{if (occupied(a[i],f)) v |= bit(c);});
    basis.push(v);
  }
  return basis;
}
export function certify(board,state,target) {
  const witness = board.basis.find(v => count(v & (state ^ bit(target))) % 2);
  return witness === undefined ? null : {
    witness, currentParity: count(witness & state)%2, targetParity: Number(occupied(witness,target))
  };
}
// The graph is acyclic: every edge removes exactly one marble.
export function solve(board,state=board.start,target=board.target,budget=120000) {
  const certificate=certify(board,state,target);
  if (certificate) return {status:'excluded',certificate,visited:0};
  const dead=new Set(),path=[];
  let visited=0, exhausted=false;
  function visit(s) {
    if (won(s,target)) return true;
    if (dead.has(s)) return false;
    if (visited>=budget) {exhausted=true; return false;}
    visited++;
    for (const m of board.moves) if (legal(s,m)) {
      path.push(m);
      if (visit(s ^ m.flip)) return true;
      path.pop();
      if (exhausted) return false;
    }
    dead.add(s);
    return false;
  }
  if (visit(state)) return {status:'solved',path,visited};
  return {status:exhausted?'limit':'unreachable',visited};
}
export const notation=(b,m)=>b.holes[m.from].label+' → '+b.holes[m.to].label;

// All attainable one-marble finishes, grouped by the next legal jump.
// A cached result describes the remaining game from one position, regardless
// of the route used to get there. Only fully explored positions enter the memo.
export function compareJumps(board, state=board.start, budget=60000) {
  const memo=new Map();
  const classEndpoints=board.holes.reduce((mask,_,i)=>
    certify(board,state,i) ? mask : mask|bit(i),0);
  let expanded=0;
  function finishes(s) {
    if ((s & (s-1))===0) return {endpoints:s,complete:true};
    const known=memo.get(s);
    if (known) return known;
    if (!classEndpoints) return {endpoints:0,complete:true};
    if (expanded>=budget) return {endpoints:0,complete:false};
    expanded++;
    let endpoints=0,complete=true;
    for (const m of board.moves) {
      if (!legal(s,m)) continue;
      const next=finishes(s ^ m.flip);
      endpoints |= next.endpoints;
      if (!next.complete) complete=false;
      if (endpoints===classEndpoints) {complete=true;break;}
    }
    const result={endpoints,complete};
    if (complete) memo.set(s,result);
    return result;
  }
  const branches=board.moves.filter(m=>legal(state,m)).map(move=>({
    move,classEndpoints,...finishes(state ^ move.flip)
  }));
  const endpoints=branches.reduce((mask,branch)=>mask|branch.endpoints,
    count(state)===1 ? state : 0);
  return {branches,endpoints,complete:branches.every(b=>b.complete),expanded,budget};
}
export function branchOutcome(branch,target) {
  if (occupied(branch.endpoints,target)) return 'winning';
  return branch.complete || !occupied(branch.classEndpoints,target) ? 'losing' : 'undetermined';
}
