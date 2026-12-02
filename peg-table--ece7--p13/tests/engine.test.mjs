import test from 'node:test'
import assert from 'node:assert/strict'
import {
  card,
  face,
  start,
  play,
  legal,
  seededDeal,
  combinations,
  finishGreedy,
  endgame,
  targetFor,
  endgameChoices,
  replay,
  deal,
} from '../engine.mjs'

function combos(ranks) {
  return combinations(
    ranks.map((r) => card(r, 0)),
    ranks.reduce((n, r) => n + Math.min(r, 10), 0),
  )
}
const points = (rs) => combos(rs).map((a) => a.pts)
function onePile(rs) {
  let s = start([rs.map((r, i) => card(r, i % 4)), [], [], []])
  while (s.left) s = play(s, 0)
  return s
}
test('pair ranks differ from point values; count stop and accumulated awards', () => {
  assert.deepEqual(points([11, 12]), [])
  assert.deepEqual(points([3, 3]), [2])
  assert.deepEqual(points([3, 3, 3]), [6])
  assert.deepEqual(points([3, 3, 3, 3]), [12])
  assert.deepEqual(points([5, 5, 5]), [2, 6])
  assert.deepEqual(points([4, 6, 5]), [2, 3])
})
test('only the longest contiguous suffix, duplicates break it, ace stays low', () => {
  assert.deepEqual(points([7, 2, 4, 3]), [3])
  assert.deepEqual(points([2, 4, 3, 1]), [4])
  assert.deepEqual(points([2, 3, 3, 4]), [])
  assert.deepEqual(points([2, 2, 3, 4]), [3])
  assert.deepEqual(points([12, 13, 1]), [])
})
test('final 31 and final non-31 differ; count resets without cross-round scoring', () => {
  const s = onePile([10, 9, 8, 4])
  assert.deepEqual(s.log.at(-1).awards, [{ name: '31 点', pts: 2 }])
  assert.equal(s.score, 5)
  const t = onePile([10, 9, 8, 8])
  assert.equal(t.log[2].stop, '封轮')
  assert.equal(t.log[3].count, 8)
  assert.deepEqual(t.log[3].awards, [{ name: '末张', pts: 1 }])
  assert.equal(t.score, 5)
  assert.deepEqual(
    onePile([7, 8])
      .log.at(-1)
      .awards.map((x) => x.pts),
    [2, 1],
  )
  assert.deepEqual(
    onePile([10, 10, 1, 10])
      .log.at(-1)
      .awards.map((x) => x.name),
    ['31 点'],
  )
})
test('an alternative legal pile prevents an early go and rejects overflow without mutation', () => {
  let s = start([
    [card(10, 0), card(10, 1), card(9, 0), card(10, 3)],
    [card(2, 1)],
    [],
    [],
  ])
  for (let i = 0; i < 3; i++) s = play(s, 0)
  assert.deepEqual(legal(s), [1])
  assert.throws(() => play(s, 0))
  assert.equal(s.count, 29)
  s = play(s, 1)
  assert.equal(s.log.at(-1).stop, '满 31')
  assert.equal(s.count, 0)
  assert.equal(s.hand, 2)
  assert.deepEqual(legal(s), [0])
})
test('52-card seeds reproduce; replay and reachable targets for 100 different decks', () => {
  for (let i = 0; i < 100; i++) {
    const spec = { mode: 'table', seed: '牌桌-' + i },
      s = deal(spec)
    assert.equal(new Set(s.columns.flat().map(face)).size, 52)
    assert.deepEqual(s.columns, seededDeal(spec.seed))
    const f = finishGreedy(s)
    assert.equal(f.left, 0)
    assert.equal(f.log.length, 52)
    assert.ok(f.log.every((e) => e.count <= 31))
    assert.ok(f.score >= targetFor(s, spec))
    assert.deepEqual(
      replay(
        spec,
        f.log.map((e) => e.col),
      ),
      f,
    )
  }
  assert.notDeepEqual(seededDeal('a'), seededDeal('b'))
})
test('eight-card solution, exact ledger and losing greedy baseline', () => {
  const spec = { mode: 'lesson', seed: 'END-08' }
  const s = replay(spec, [3, 0, 1, 0, 3, 2, 1, 2])
  assert.equal(s.score, 21)
  assert.deepEqual(
    s.log.map((e) => e.score),
    [0, 0, 3, 7, 14, 19, 20, 21],
  )
  assert.equal(finishGreedy(start(endgame())).score, 11)
  assert.equal(targetFor(deal(spec), spec), 18)
})
test('invalid replay data rejected', () => {
  const spec = { mode: 'lesson', seed: 'END-08' }
  for (const moves of [null, [4], ['0'], [0, 0, 0], new Array(9).fill(1)])
    assert.throws(() => replay(spec, moves))
  for (const invalid of [
    { mode: 'x', seed: 'x' },
    { mode: 'table', seed: ' ' },
    { mode: 'table', seed: 'x'.repeat(49) },
  ])
    assert.throws(() => deal(invalid))
})

test('counterfactual ceilings have playable optimal witnesses at each step', () => {
  const spec = { mode: 'lesson', seed: 'END-08' }
  let s = deal(spec)
  assert.deepEqual(
    endgameChoices(s).map((c) => c.score),
    [16, 16, 18, 21],
  )
  const win = [3, 0, 1, 0, 3, 2, 1, 2]
  for (let step = 0; step < win.length; step++) {
    const choices = endgameChoices(s)
    for (const choice of choices) {
      const terminal = replay(spec, [
        ...win.slice(0, step),
        ...choice.line.map((e) => e.col),
      ])
      assert.equal(terminal.left, 0)
      assert.equal(terminal.score, choice.score)
      assert.equal(choice.line[0].col, choice.col)
    }
    s = play(s, win[step])
  }
  assert.deepEqual(endgameChoices(s), [])
  assert.throws(() => endgameChoices(deal({ mode: 'table', seed: '0317' })))
})
