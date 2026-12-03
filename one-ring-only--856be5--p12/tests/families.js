const assert = require('node:assert/strict')
const E = require('../engine')
const levels = require('../levels')

// Enumerate without the engine's bit masks, prefix pruning or optimum solver.
function oracle(l) {
  const table = new Map()
  for (let word = 0; word < 4 ** l.slots; word++) {
    const score = [], used = [0, 0]
    const counts = Array(l.target.length).fill(0)
    let digits = word
    for (let t = 0; t < l.slots; t++) {
      const action = digits % 4
      score.push(action)
      digits = Math.floor(digits / 4)
      for (let k = 0; k < 2; k++) {
        if (!(action & (1 << k))) continue
        used[k]++
        l.kernels[k].forEach(d => counts[t + d]++)
      }
    }
    if (used.some((n,k) => n > l.stock[k])) continue
    const target = counts.map(n => n % 2).join('')
    const cost = used[0] + used[1]
    if (!table.has(target) || cost < table.get(target).cost) table.set(target, {cost, scores:[]})
    if (cost === table.get(target).cost) table.get(target).scores.push(score.join(''))
  }
  return table
}
function first(score) {
  const i = score.findIndex(n => n)
  return i + '/' + (score[i] || 0)
}
let cases = 0
function check(l,reference) {
  const family = E.optimalFamily(l, Array(l.slots).fill(2))
  cases++
  if (!reference) return assert.equal(family, null)
  assert.equal(family.count, reference.scores.length)
  assert.equal(family.cost, reference.cost)
  assert(reference.scores.includes(family.primary.join('')))
  const starts = new Set(reference.scores.map(s => first([...s].map(Number))))
  assert.equal(family.firstCount, starts.size)
  if (reference.scores.length === 1) return assert.equal(family.alternate, null)
  assert(reference.scores.includes(family.alternate.join('')))
  assert.notDeepEqual(family.primary, family.alternate)
  if (starts.size > 1) assert.notEqual(first(family.alternate),first(family.primary))
}
const chapters = levels.map(l => {
  const ref = oracle(l).get(l.target)
  check(l,ref)
  return {chapter:l.name,cost:ref.cost,optimalScores:ref.scores.length}
})
for (const kernels of [[[0,1],[0,1]],[[0,1],[0,2]],[[0,1,3],[0,2]]]) {
  const slots=4, stock=[2,2], length=slots+Math.max(...kernels.flat())
  const base={slots,kernels,stock,target:'0'.repeat(length)}, table=oracle(base)
  for(let word=0; word<2**length; word++) {
    const target=word.toString(2).padStart(length,'0')
    check({...base,target},table.get(target))
  }
}
console.log(JSON.stringify({cases,chapters},null,2))
