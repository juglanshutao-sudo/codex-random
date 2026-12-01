'use strict';
const Parlor = (() => {
  const START = [[[4,4],[2,5],[1,2]], [[1,5],[4,4],[3,6,3]]];
  const CHALLENGE_SEED = 1932;
  function copy(boards) { return boards.map(board => board.map(column => [...column])); }
  function initial(mode) {
    return mode === 'study' ? copy(START) : [[[],[],[]],[[],[],[]]];
  }
  function scoreColumn(column) {
    const n = Array(7).fill(0);
    for (const face of column) n[face]++;
    return n.reduce((sum, count, face) => sum + face * count * count, 0);
  }
  function scores(boards) {
    return boards.map(board => board.reduce((sum, col) => sum + scoreColumn(col),0));
  }
  function full(boards) { return boards.some(board => board.every(column => column.length === 3)); }
  function legal(board) { return [0,1,2].filter(i => board[i].length < 3); }
  function place(boards, player, face, lane) {
    if (![0,1].includes(player) || !Number.isInteger(face) || face<1 || face>6 ||
        !legal(boards[player]).includes(lane) || full(boards)) throw Error('这一步无法落骰。');
    const next = copy(boards);
    next[player][lane].push(face);
    next[1-player][lane] = next[1-player][lane].filter(v => v !== face);
    return next;
  }
  function faceAt(record, ply) {
    if (record.mode === 'study' && ply === 0) return 4;
    // A keyed unsigned 32-bit mixer makes a die independently addressable by ply.
    let value = (record.seed + Math.imul(ply+1,0x9e3779b9)) >>> 0;
    value = Math.imul(value ^ (value >>> 16),0x21f0aaad);
    value = Math.imul(value ^ (value >>> 15),0x735a2d97);
    value = (value ^ (value >>> 15)) >>> 0;
    return 1+Math.floor(value / 4294967296 * 6);
  }
  function payoff(boards, player) {
    const s=scores(boards), gap=s[player]-s[1-player];
    return gap + (full(boards) ? 200*Math.sign(gap) : 0);
  }
  function computer(boards, face) {
    let bestLane, best=-Infinity;
    for (const lane of legal(boards[1])) {
      const next = place(boards,1,face,lane);
      let value=0;
      if (full(next)) value=payoff(next,1);
      else for (let future=1; future<=6; future++) {
        const replies=legal(next[0]).map(c => payoff(place(next,0,future,c),1));
        value+=Math.min(...replies)/6;
      }
      if (value > best+1e-9) { best=value; bestLane=lane; }
    }
    return bestLane;
  }
  // The study lens measures score difference only, with an opponent minimizing it.
  // It deliberately has no access to the record, seed, or subsequent actual die.
  function alternatives(boards, face) {
    if (full(boards)) return [];
    return legal(boards[0]).map(lane => {
      const next=place(boards,0,face,lane), [mine,theirs]=scores(next);
      const gap=mine-theirs, replies=[];
      if (!full(next)) {
        for (let value=1;value<=6;value++) {
          let worst=null;
          for (const reply of legal(next[1])) {
            const end=place(next,1,value,reply), tally=scores(end);
            const outcome={face:value,lane:reply,gap:tally[0]-tally[1],terminal:full(end)};
            if (!worst || outcome.gap<worst.gap) worst=outcome;
          }
          replies.push(worst);
        }
      }
      const meanGap=replies.length ? replies.reduce((sum,r)=>sum+r.gap,0)/6 : gap;
      return {lane,gap,replies,meanGap};
    });
  }
  function newRecord(mode,seed) { return {version:1,mode,seed:mode==='study'?CHALLENGE_SEED:seed,moves:[]}; }
  function at(record, index=record.moves.length) {
    let pos=initial(record.mode);
    for (let i=0;i<index;i++) pos=place(pos,i%2,faceAt(record,i),record.moves[i]);
    return pos;
  }
  function validate(raw) {
    if (!raw || raw.version!==1 || !['study','duel'].includes(raw.mode) ||
        !Number.isInteger(raw.seed) || raw.seed<0 || raw.seed>4294967295 ||
        (raw.mode==='study' && raw.seed!==CHALLENGE_SEED) || !Array.isArray(raw.moves)) throw Error('棋谱格式或种子无效。');
    let pos=initial(raw.mode);
    for (let i=0;i<raw.moves.length;i++) {
      const face=faceAt(raw,i), lane=raw.moves[i];
      if (i%2 && computer(pos,face)!==lane) throw Error('电脑走法与本版规则不符。');
      pos=place(pos,i%2,face,lane);
    }
    return {version:1,mode:raw.mode,seed:raw.seed,moves:raw.moves.slice()};
  }
  return {CHALLENGE_SEED,initial,scoreColumn,scores,full,legal,place,faceAt,computer,alternatives,newRecord,at,validate};
})();
if (typeof module !== 'undefined') module.exports=Parlor;
