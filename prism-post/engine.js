(function (root, factory) {
  'use strict'
  if (typeof module === 'object' && module.exports) module.exports = factory()
  else root.Optics = factory()
})(globalThis, function () {
  'use strict'

  // Directions proceed clockwise, so the opposite of a direction is dir ^ 2.
  const directions = ['E', 'S', 'W', 'N']
  const dx = [1, 0, -1, 0]
  const dy = [0, 1, 0, -1]
  const tileTypes = new Set(['source', 'receiver', 'mirror', 'splitter', 'wall'])
  const key = (x, y) => x + ',' + y
  const isOptic = tile => tile.type === 'mirror' || tile.type === 'splitter'
  const inRange = (value, low, high) => Number.isInteger(value) && value >= low && value <= high

  function checkLevel(level, requireEndpoints) {
    if (!level || typeof level !== 'object' || Array.isArray(level)) return '关卡格式无效。'
    if (!inRange(level.w, 4, 10) || !inRange(level.h, 4, 8)) return '棋盘宽度须为 4 至 10 格，高度须为 4 至 8 格。'
    if (!Array.isArray(level.tiles) || level.tiles.length > level.w * level.h) return '元件列表无效或超出棋盘容量。'
    if (level.id !== undefined && !(Number.isSafeInteger(level.id) ||
      (typeof level.id === 'string' && level.id.length <= 160))) return '关卡编号无效。'
    if (level.title !== undefined && (typeof level.title !== 'string' || level.title.length > 160)) return '关卡标题最多可写 160 个字符。'
    if (level.brief !== undefined && (typeof level.brief !== 'string' || level.brief.length > 1000)) return '关卡说明最多可写 1000 个字符。'

    const occupied = new Set()
    let sources = 0
    let receivers = 0
    let movable = 0
    for (const tile of level.tiles) {
      if (!tile || !tileTypes.has(tile.type)) return '棋盘上有未知元件。'
      if (!inRange(tile.x, 0, level.w - 1) || !inRange(tile.y, 0, level.h - 1)) return '元件坐标超出了棋盘。'
      const position = tile.y * level.w + tile.x
      if (occupied.has(position)) return '同一格只能放置一个元件。'
      occupied.add(position)
      if (tile.type === 'source' || tile.type === 'receiver') {
        if (!inRange(tile.color, 1, 7)) return '光源和收件器的颜色须在 1 至 7 之间。'
      }
      if (tile.type === 'source') {
        if (!directions.includes(tile.dir)) return '光源方向须为东、南、西、北之一。'
        sources++
      }
      if (tile.type === 'receiver') receivers++
      if (isOptic(tile)) {
        if (tile.turn !== 0 && tile.turn !== 1) return '镜面方向须为 0 或 1。'
        if (tile.fixed !== undefined && typeof tile.fixed !== 'boolean') return '镜面是否锁定须为布尔值。'
        if (!tile.fixed) movable++
      }
    }
    if (movable > 12) return '每关最多可放置 12 个可旋转元件。'
    if (requireEndpoints && !sources) return '请至少放置一个光源。'
    if (requireEndpoints && !receivers) return '请至少放置一个收件器。'
    return null
  }

  function validate(level) {
    return checkLevel(level, true)
  }

  function prepare(level, turns) {
    const size = level.w * level.h
    const cells = new Array(size)
    const neighbors = new Int16Array(size * 4)
    const baseTurns = new Uint8Array(size)
    const toggleBits = new Uint16Array(size)
    const movableKeys = []
    const sources = []
    const receivers = []
    for (let cell = 0; cell < size; cell++) {
      const x = cell % level.w
      const y = Math.floor(cell / level.w)
      for (let dir = 0; dir < 4; dir++) {
        const nx = x + dx[dir]
        const ny = y + dy[dir]
        neighbors[cell * 4 + dir] = nx < 0 || nx >= level.w || ny < 0 || ny >= level.h ? -1 : ny * level.w + nx
      }
    }
    for (const tile of level.tiles) {
      const cell = tile.y * level.w + tile.x
      cells[cell] = tile
      if (tile.type === 'source') {
        const edge = cell * 4 + directions.indexOf(tile.dir)
        sources.push((edge << 3) | tile.color)
      }
      if (tile.type === 'receiver') receivers.push(cell)
      if (isOptic(tile)) {
        baseTurns[cell] = tile.turn
        if (tile.fixed) continue
        const coordinate = key(tile.x, tile.y)
        toggleBits[cell] = 1 << movableKeys.length
        movableKeys.push(coordinate)
        const override = turns && turns[coordinate]
        if (override === 0 || override === 1) baseTurns[cell] = override
      }
    }
    return { w: level.w, cells, neighbors, baseTurns, toggleBits, movableKeys, sources, receivers,
      seen: new Uint8Array(size * 4), light: new Uint8Array(size), stack: [] }
  }

  // An undirected segment is shared even when rays traverse it in opposite directions.
  function recordSegment(board, segments, cell, dir, next, color) {
    const edge = cell * 4 + dir
    const id = next < 0 ? edge : Math.min(edge, next * 4 + (dir ^ 2))
    const previous = segments.get(id)
    if (previous) {
      previous.color |= color
      return
    }
    const x = cell % board.w
    const y = Math.floor(cell / board.w)
    const length = next < 0 ? 0.5 : 1
    segments.set(id, { x1: x, y1: y, x2: x + dx[dir] * length, y2: y + dy[dir] * length, color })
  }

  function propagate(board, flips, segments) {
    const { seen, light, stack } = board
    seen.fill(0)
    light.fill(0)
    stack.push(...board.sources)
    while (stack.length) {
      const ray = stack.pop()
      const edge = ray >> 3
      const dir = edge & 3
      const next = board.neighbors[edge]
      // A directed edge can carry each primary only once, even inside a loop.
      const fresh = (ray & 7) & ~seen[edge]
      if (!fresh) continue
      seen[edge] |= fresh
      if (segments) recordSegment(board, segments, edge >> 2, dir, next, fresh)
      if (next < 0) continue
      const tile = board.cells[next]
      if (!tile || tile.type === 'splitter') stack.push(((next * 4 + dir) << 3) | fresh)
      if (!tile) continue
      if (tile.type === 'receiver') light[next] |= fresh
      if (isOptic(tile)) {
        const turn = board.baseTurns[next] ^ Number(Boolean(flips & board.toggleBits[next]))
        const reflected = dir ^ (turn ? 1 : 3)
        stack.push(((next * 4 + reflected) << 3) | fresh)
      }
    }
    let matched = 0
    for (const cell of board.receivers) {
      if (light[cell] === board.cells[cell].color) matched++
    }
    return matched
  }

  function trace(level, turns = {}) {
    if (checkLevel(level, false)) return { segments: [], received: {}, matched: 0, total: 0, solved: false }
    const board = prepare(level, turns)
    const segments = new Map()
    const matched = propagate(board, 0, segments)
    const received = {}
    for (const cell of board.receivers) {
      const { x, y } = board.cells[cell]
      received[key(x, y)] = board.light[cell]
    }
    const total = board.receivers.length
    return { segments: Array.from(segments.values()), received, matched, total, solved: total > 0 && matched === total }
  }

  function solve(level, turns = {}) {
    if (validate(level)) return null
    const board = prepare(level, turns)
    const count = board.movableKeys.length
    // A binary optic never needs two turns. Search sets of increasing size.
    function search(start, remaining, flips) {
      if (!remaining) return propagate(board, flips, null) === board.receivers.length ? flips : -1
      for (let index = start; index <= count - remaining; index++) {
        const result = search(index + 1, remaining - 1, flips | (1 << index))
        if (result !== -1) return result
      }
      return -1
    }
    for (let distance = 0; distance <= count; distance++) {
      const answer = search(0, distance, 0)
      if (answer !== -1) return board.movableKeys.filter((coordinate, index) => answer & (1 << index))
    }
    return null
  }

  return { key, validate, trace, solve }
})
