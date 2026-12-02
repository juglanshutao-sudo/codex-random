// Codes are suit + rank. Seats run clockwise from north.
export const ranks = '23456789TJQKA';
export function createState(board) {
  if (!board || !Array.isArray(board.hands) || board.hands.length !== 4) throw Error('须提供北、东、南、西四手牌');
  const size = board.hands[0]?.length;
  if (!Number.isInteger(size) || size < 1 || size > 3 ||
      board.hands.some(hand => !Array.isArray(hand) || hand.length !== size)) throw Error('四家各需等量的一至三张牌');
  const deck = board.hands.flat();
  if (deck.some(c => typeof c !== 'string' || !/^[SHDC][2-9TJQKA]$/.test(c)) || new Set(deck).size !== size * 4) throw Error('牌谱含无效或重复的牌');
  if (!Number.isInteger(board.leader) || board.leader < 0 || board.leader > 3 ||
      !['N','S','H','D','C'].includes(board.trump) || !Number.isInteger(board.target) ||
      board.target < 0 || board.target > size) throw Error('首引、将牌或目标格式错误');
  return {hands: board.hands.map(h => [...h]), leader: board.leader, turn: board.leader,
    trump: board.trump, table: [], won: 0, tricks: []};
}
export function legal(state) {
  const hand = state.hands[state.turn];
  const suit = state.table[0]?.card[0];
  const following = hand.filter(c => c[0] === suit);
  return following.length ? following : [...hand];
}
export function winningCard(table,trump) {
  const lead = table[0].card[0];
  function strength({card}) {
    return (card[0] === trump ? 26 : card[0] === lead ? 13 : 0) + ranks.indexOf(card[1]);
  }
  return table.reduce((high, entry) => strength(entry)>strength(high) ? entry : high);
}
function advance(state, card) {
  const hands = [...state.hands];
  hands[state.turn] = hands[state.turn].filter(c => c !== card);
  const table = [...state.table,{seat:state.turn,card}];
  if (table.length < 4) return {...state, hands, table, turn:(state.turn+1)%4};
  const winner = winningCard(table,state.trump).seat;
  const trick = {leader:state.leader, cards:table, winner};
  return {...state,hands,table:[],leader:winner,turn:winner,
    won:state.won + Number(winner%2===0),tricks:[...state.tricks,trick]};
}
export function play(state,card) {
  if (!legal(state).includes(card)) throw Error('此牌不在手中或违反跟牌规则');
  return advance(state,card);
}
export function choices(state) {
  // Each call scopes its transposition table to one strain and deal.
  const memo = new Map();
  function value(s) {
    const cards = legal(s);
    if (!cards.length) return s.won;
    const key = [s.hands.map(h=>h.join('')).join('/'),s.leader,s.table.map(a=>a.card).join(''),s.won].join('|');
    if (!memo.has(key)) {
      const scores = cards.map(c=>value(advance(s,c)));
      memo.set(key, s.turn%2 ? Math.min(...scores) : Math.max(...scores));
    }
    return memo.get(key);
  }
  return Object.fromEntries(legal(state).map(c=>[c,value(advance(state,c))]));
}
export function replay(board,actions) {
  let state = createState(board);
  if (!Array.isArray(actions) || actions.length > board.hands[0].length*4) throw Error('出牌历史长度错误');
  for (const action of actions) {
    if (!action || action.seat !== state.turn) throw Error('出牌座次错误');
    state = play(state,action.card);
  }
  return state;
}
export function readRecord(raw) {
  if (!raw || raw.format !== 'last-trick/1') throw Error('需要 last-trick/1 格式的 JSON 牌谱');
  replay(raw.board, raw.actions);
  if (raw.board.hands[0].length !== 3) throw Error('牌室只接受每家三张的残局');
  const achievable = Object.values(choices(createState(raw.board)));
  const limit = raw.board.leader%2 ? Math.min(...achievable) : Math.max(...achievable);
  if (raw.board.target > limit) throw Error('目标超过南北方可确保的墩数');
  const {hands,leader,trump,target} = raw.board;
  const board = {hands:hands.map(hand=>[...hand]),leader,trump,target};
  return {format:'last-trick/1', board, actions:raw.actions.map(({seat,card})=>({seat,card}))};
}
