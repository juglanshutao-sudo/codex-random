export const ranks = [
  'A',
  '2',
  '3',
  '4',
  '5',
  '6',
  '7',
  '8',
  '9',
  '10',
  'J',
  'Q',
  'K',
]
export const suits = ['♠', '♥', '♣', '♦']
export function card(rank, suit) {
  return { rank, suit }
}
export function face(c) {
  return ranks[c.rank - 1] + suits[c.suit]
}
export function value(c) {
  return Math.min(c.rank, 10)
}
export function seededDeal(seed) {
  // FNV-1a over UTF-16 followed by Mulberry32 and Fisher–Yates.
  let word = 2166136261
  for (let i = 0; i < seed.length; i++)
    word = Math.imul(word ^ seed.charCodeAt(i), 16777619)
  function random() {
    word = (word + 0x6d2b79f5) >>> 0
    let t = Math.imul(word ^ (word >>> 15), 1 | word)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
  const deck = suits.flatMap((_, s) => ranks.map((_, r) => card(r + 1, s)))
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1))
    ;[deck[i], deck[j]] = [deck[j], deck[i]]
  }
  return suits.map((_, i) => deck.slice(i * 13, (i + 1) * 13))
}
export function start(columns) {
  return {
    columns,
    tail: [],
    count: 0,
    score: 0,
    hand: 1,
    log: [],
    left: columns.reduce((n, c) => n + c.length, 0),
  }
}
export function legal(state) {
  return state.columns
    .map((c, i) => (c.length && state.count + value(c[0]) <= 31 ? i : -1))
    .filter((i) => i >= 0)
}
export function combinations(tail, total) {
  const last = tail.at(-1)
  const awards = []
  if (total === 15 || total === 31)
    awards.push({ name: String(total) + ' 点', pts: 2 })
  let same = 1
  for (let i = tail.length - 2; i >= 0 && tail[i].rank === last.rank; i--)
    same++
  if (same >= 2)
    awards.push({
      name: ['对子', '三条', '四条'][same - 2],
      pts: same * (same - 1),
    })
  const seen = new Set()
  let low = 14,
    high = 0,
    best = 0
  for (let i = tail.length - 1; i >= 0; i--) {
    const r = tail[i].rank
    if (seen.has(r)) break
    seen.add(r)
    low = Math.min(low, r)
    high = Math.max(high, r)
    if (seen.size >= 3 && high - low + 1 === seen.size) best = seen.size
  }
  if (best) awards.push({ name: best + ' 张顺子', pts: best })
  return awards
}
export function play(state, col) {
  if (!Number.isInteger(col) || !legal(state).includes(col))
    throw Error('该列没有可出的牌')
  const picked = state.columns[col][0]
  const tail = [...state.tail, picked]
  const columns = state.columns.map((c, i) => (i === col ? c.slice(1) : c))
  const count = state.count + value(picked)
  const left = state.left - 1
  const awards = combinations(tail, count)
  const stop =
    count === 31
      ? '满 31'
      : !left
        ? '末张'
        : columns.every((c) => !c[0] || value(c[0]) + count > 31)
          ? '封轮'
          : ''
  if (stop && count !== 31) awards.push({ name: stop, pts: 1 })
  const delta = awards.reduce((n, a) => n + a.pts, 0)
  const score = state.score + delta
  const entry = {
    col,
    card: picked,
    hand: state.hand,
    count,
    awards,
    delta,
    score,
    stop,
  }
  return {
    columns,
    tail: stop ? [] : tail,
    count: stop ? 0 : count,
    hand: state.hand + (stop && left ? 1 : 0),
    left,
    score,
    log: [...state.log, entry],
  }
}
export function greedy(state) {
  let best = null
  for (const i of legal(state)) {
    const next = play(state, i)
    if (!best || next.score > best.score) best = next
  }
  return best
}
export function finishGreedy(state) {
  while (state.left) state = greedy(state)
  return state
}
export const endgame = () => seededDeal('46').map((c) => c.slice(0, 2))
export function deal(spec) {
  if (
    !spec ||
    !['table', 'lesson'].includes(spec.mode) ||
    typeof spec.seed !== 'string' ||
    !spec.seed.trim() ||
    spec.seed.length > 48
  )
    throw Error('牌局设置无效')
  return start(spec.mode === 'lesson' ? endgame() : seededDeal(spec.seed))
}
export function targetFor(state, spec) {
  return spec.mode === 'lesson'
    ? 18
    : Math.max(1, 5 * Math.floor(finishGreedy(state).score / 5))
}
export function replay(spec, moves) {
  let state = deal(spec)
  if (!Array.isArray(moves) || moves.length > state.left)
    throw Error('出牌记录过长或格式有误')
  for (const col of moves) state = play(state, col)
  return state
}

// All eight cards are public in the lesson. Each row has an attainable witness:
// tied continuations keep the first route in ascending column order.
export function endgameChoices(state) {
  if (state.left > 8) throw Error('精确推演仅用于不超过八张的残局')
  function bestLeaf(position) {
    if (!position.left) return position
    let best = null
    for (const col of legal(position)) {
      const leaf = bestLeaf(play(position, col))
      if (!best || leaf.score > best.score) best = leaf
    }
    return best
  }
  return legal(state).map((col) => {
    const leaf = bestLeaf(play(state, col))
    return { col, score: leaf.score, line: leaf.log.slice(state.log.length) }
  })
}
