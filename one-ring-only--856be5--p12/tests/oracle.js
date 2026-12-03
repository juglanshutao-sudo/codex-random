const assert = require('node:assert/strict')
const E = require('../engine')
// Independent exhaustive oracle. No engine helpers for rendering or scoring.
function catalogue(slots, kernels, stock) {
  const best = new Map()
  const n = slots + Math.max(...kernels.flat())
  for (let word = 0; word < 4 ** slots; word++) {
    const beats = Array(n).fill(0), used = [0, 0]
    for (let t = 0; t < slots; t++) {
      const pair = Math.floor(word / (4 ** t)) % 4
      for (let k = 0; k < 2; k++) {
        if (Math.floor(pair / (2 ** k)) % 2 === 0) continue
        used[k]++
        for (const delay of kernels[k]) beats[t + delay]++
      }
    }
    if (used.every((x, i) => x <= stock[i])) {
      const key = beats.map(x => x % 2).join('')
      best.set(key, Math.min(best.get(key) ?? Infinity, used[0] + used[1]))
    }
  }
  return best
}
function verifySmallTargets() {
let tried = 0, impossible = 0
for (const kernels of [[[0, 1], [0, 2]], [[0, 2, 3], [0, 3]], [[0, 1, 4], [0, 2, 4]]]) {
  for (const stock of [[0, 0], [1, 0], [1, 2], [3, 2], [4, 4]]) {
    const slots = 4, n = slots + Math.max(...kernels.flat()), best = catalogue(slots, kernels, stock)
    for (let mask = 0; mask < 2 ** n; mask++) {
      const target = mask.toString(2).padStart(n, '0'), level = {slots, kernels, stock, target}
      const result = E.solve(level)
      assert.equal(result?.cost, best.get(target))
      if (result) {
        assert(E.isScore(level, result.score))
        assert.equal(E.render(level, result.score), target)
      } else impossible++
      tried++
    }
  }
}
console.log(JSON.stringify({targetsChecked: tried, impossible, mismatches: 0, coverage:'15 inventory/kernel configurations, 4 input beats, full target space including tail'}))
}
if (require.main === module) verifySmallTargets()
module.exports = {catalogue}
