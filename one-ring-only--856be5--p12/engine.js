/* The score is an array of two-bit masks. Bit 0 is wood, bit 1 is brass. */
;(function (root) {
  'use strict'
  const countBits = value => (value & 1) + ((value >> 1) & 1)
  const length = level => level.slots + Math.max(...level.kernels.flat())
  function validate(level) {
    if (!level || typeof level !== 'object') throw Error('需要一份暗号对象。')
    if (!Number.isInteger(level.slots) || level.slots < 2 || level.slots > 12) throw Error('可敲拍数 slots 须为 2 至 12 的整数。')
    if (!Array.isArray(level.kernels) || level.kernels.length !== 2) throw Error('kernels 需要木、铜两组延迟。')
    for (const kernel of level.kernels) {
      if (!Array.isArray(kernel) || !kernel.includes(0) || kernel.length < 2 ||
          kernel.some(x => !Number.isInteger(x) || x < 0 || x > 4) || new Set(kernel).size !== kernel.length) {
        throw Error('每轨延迟须含 0 和至少一个回声，使用互异的 0 至 4 整数。')
      }
    }
    if (!Array.isArray(level.stock) || level.stock.length !== 2 || level.stock.some(x => !Number.isInteger(x) || x < 0 || x > level.slots)) throw Error('stock 需要两项库存，各为 0 至可敲拍数的整数。')
    if (typeof level.target !== 'string' || !/^[01]+$/.test(level.target) || level.target.length !== length(level)) throw Error('目标须是含尾音的 ' + length(level) + ' 位 0/1 字符串。')
    return level
  }
  function usage(score) {
    return [0, 1].map(track => score.filter(x => x & (1 << track)).length)
  }
  function isScore(level, score) {
    return Array.isArray(score) && score.length === level.slots &&
      score.every(x => Number.isInteger(x) && x >= 0 && x <= 3) &&
      usage(score).every((n, i) => n <= level.stock[i])
  }
  function arrivals(level, score) {
    const byBeat = Array.from({ length: length(level) }, () => [])
    score.forEach((pair, origin) => level.kernels.forEach((kernel, track) => {
      if (pair & (1 << track)) for (const delay of kernel) byBeat[origin + delay].push({track, origin, delay})
    }))
    return byBeat
  }
  function render(level, score) {
    return arrivals(level, score).map(beat => beat.length % 2).join('')
  }
  // Once beat t matches, no later strike can affect it. Keep only pending parity,
  // used stock and the closest predecessor for an otherwise identical frontier.
  function solve(level, preference = Array(level.slots).fill(0)) {
    validate(level)
    const masks = level.kernels.map(kernel => kernel.reduce((mask, d) => mask | (1 << d), 0))
    const start = {pending: 0, a: 0, b: 0, edits: 0, parent: null, action: 0}
    let frontier = [start]
    for (let t = 0; t < level.target.length; t++) {
      const next = new Map()
      const canStrike = t < level.slots
      for (const state of frontier) {
        for (let action = 0; action < (canStrike ? 4 : 1); action++) {
          const a = state.a + (action & 1), b = state.b + (action >> 1)
          if (a > level.stock[0] || b > level.stock[1]) continue
          const atBeat = state.pending ^ (action & 1 ? masks[0] : 0) ^ (action & 2 ? masks[1] : 0)
          if ((atBeat & 1) !== Number(level.target[t])) continue
          const pending = atBeat >> 1
          const edits = state.edits + (canStrike ? countBits(action ^ preference[t]) : 0)
          const key = (pending * 13 + a) * 13 + b
          const prior = next.get(key)
          if (!prior || edits < prior.edits) next.set(key, {pending, a, b, edits, parent: state, action})
        }
      }
      frontier = next.values()
    }
    let best = null
    for (const state of frontier) {
      if (!best || state.a + state.b < best.a + best.b || (state.a + state.b === best.a + best.b && state.edits < best.edits)) best = state
    }
    if (!best) return null
    const score = []
    for (let step = best; step.parent; step = step.parent) score.push(step.action)
    return {score: score.reverse().slice(0, level.slots), cost: best.a + best.b}
  }
  function firstStrike(score) {
    const beat = score.findIndex(mask => mask !== 0)
    return {beat, action: score[beat] || 0}
  }
  // Both kernels contain the immediate strike. Once wood is chosen the target
  // fixes brass on this beat, so the full 12-slot search has at most 4096 leaves.
  function optimalFamily(level, preference) {
    const best = solve(level, preference)
    if (!best) return null
    const primary = best.score, family = {cost:best.cost, primary, alternate:null, count:0, firstCount:0}
    const starts = new Set(), first = firstStrike(primary)
    const masks = level.kernels.map(kernel => kernel.reduce((mask,d) => mask | (1 << d),0))
    const score = Array(level.slots).fill(0)
    let alternateHasDifferentStart = false
    function visit(t,pending,wood,brass,changed) {
      if (t === level.slots) {
        if (wood + brass !== best.cost) return
        for (let b = t; b < level.target.length; b++,pending >>= 1)
          if ((pending & 1) !== Number(level.target[b])) return
        family.count++
        const start = firstStrike(score)
        starts.add(start.beat * 4 + start.action)
        const differentStart = start.beat !== first.beat || start.action !== first.action
        if (changed && (!family.alternate || (differentStart && !alternateHasDifferentStart))) {
          family.alternate = score.slice()
          alternateHasDifferentStart = differentStart
        }
        return
      }
      for (let a = 0; a <= 1; a++) {
        const b = (pending & 1) ^ a ^ Number(level.target[t])
        if (wood + a > level.stock[0] || brass + b > level.stock[1] || wood + brass + a + b > best.cost) continue
        const action = a + 2*b
        score[t] = action
        const parity = pending ^ (a ? masks[0] : 0) ^ (b ? masks[1] : 0)
        visit(t + 1, parity >> 1, wood + a, brass + b, changed || action !== primary[t])
      }
    }
    visit(0,0,0,0,false)
    family.firstCount = starts.size
    return family
  }
  const api = {validate, length, arrivals, render, usage, isScore, solve, firstStrike, optimalFamily}
  if (typeof module !== 'undefined') module.exports = api
  else root.Echo = api
})(globalThis)
