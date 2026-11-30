'use strict'

const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')
const Optics = require('../engine.js')

const source = (x, y, dir, color) => ({ type: 'source', x, y, dir, color })
const receiver = (x, y, color) => ({ type: 'receiver', x, y, color })
const mirror = (x, y, turn, fixed = false) => ({ type: 'mirror', x, y, turn, fixed })
const splitter = (x, y, turn) => ({ type: 'splitter', x, y, turn })
const wall = (x, y) => ({ type: 'wall', x, y })
const board = (...tiles) => ({ w: 4, h: 4, tiles })

test('exposes the same coordinate convention in a standalone browser script', () => {
  const sandbox = {}
  vm.runInNewContext(fs.readFileSync(require.resolve('../engine.js'), 'utf8'), sandbox)
  assert.equal(sandbox.Optics.key(1, 3), '1,3')
  assert.equal(Optics.key(0, 2), '0,2')
})

test('a splitter sends a straight and reflected copy, then two colors combine on arrival', () => {
  const level = board(source(0, 1, 'E', 1), splitter(1, 1, 0), receiver(1, 0, 1),
    source(2, 3, 'N', 4), receiver(2, 1, 5))
  const result = Optics.trace(level)
  assert.deepEqual(result.received, { '1,0': 1, '2,1': 5 })
  assert.deepEqual([result.matched, result.total, result.solved], [2, 2, true])
  level.tiles[4].color = 1
  assert.equal(Optics.trace(level).matched, 1)
  assert.equal(Optics.trace(level).solved, false)
})

test('perpendicular light passes independently through an empty intersection', () => {
  const level = board(source(0, 1, 'E', 2), source(1, 3, 'N', 4),
    receiver(3, 1, 2), receiver(1, 0, 4))
  assert.deepEqual(Optics.trace(level).received, { '3,1': 2, '1,0': 4 })
})

test('opposing rays produce just one segment per edge and halt at the other source', () => {
  const result = Optics.trace(board(source(0, 1, 'E', 2), source(2, 1, 'W', 4), receiver(3, 1, 2)))
  assert.deepEqual(result.received, { '3,1': 0 })
  assert.equal(result.segments.length, 2)
  for (const segment of result.segments) {
    assert.equal(segment.color, 6)
    assert.equal(segment.y1, 1)
    assert.equal(segment.y2, 1)
  }
})

test('light can revisit a lit path with a new color and reach a receiver', () => {
  const level = board(source(0, 1, 'E', 2), splitter(1, 1, 1), source(1, 0, 'S', 4),
    receiver(1, 3, 6), receiver(3, 1, 6))
  assert.deepEqual(Optics.trace(level).received, { '1,3': 6, '3,1': 6 })
})

test('cyclic light through a splitter visits the loop once and still delivers to the branch', () => {
  const level = board(source(0, 1, 'E', 7), splitter(1, 1, 0),
    mirror(3, 1, 1), mirror(3, 3, 0), mirror(1, 3, 1), receiver(1, 0, 7))
  const result = Optics.trace(level)
  assert.equal(result.solved, true)
  assert.equal(result.segments.length, 10)
})

test('rays end at the rim and opaque tiles absorb light', () => {
  const level = board(source(0, 2, 'W', 3), source(1, 2, 'N', 1), wall(1, 1), receiver(1, 0, 1))
  const result = Optics.trace(level)
  assert.deepEqual(result.received, { '1,0': 0 })
  assert.equal(result.segments.length, 2)
  assert.ok(result.segments.some(s => s.x1 === 0 && s.y1 === 2 && s.x2 === -0.5 && s.y2 === 2 && s.color === 3))
})

test('finds a shortest solution from absolute overrides, ignoring irrelevant mirrors', () => {
  const level = board(source(0, 1, 'E', 1), mirror(1, 1, 0), mirror(1, 3, 0),
    receiver(3, 3, 1), mirror(0, 2, 0))
  assert.deepEqual(Optics.solve(level).sort(), ['1,1', '1,3'])
  assert.deepEqual(Optics.solve(level, { '1,3': 1 }), ['1,1'])
  assert.deepEqual(Optics.solve(level, { '1,3': 1, '1,1': 1 }), [])
  assert.equal(Optics.trace(level, { '1,3': 1, '1,1': 1 }).solved, true)
  assert.equal(Optics.trace(level).solved, false)
})

test('fixed mirror orientation is immutable and an impossible level has no solution', () => {
  const level = board(source(0, 1, 'E', 1), mirror(1, 1, 1, true), receiver(1, 0, 1))
  assert.equal(Optics.trace(level, { '1,1': 0 }).solved, false)
  assert.equal(Optics.solve(level, { '1,1': 0 }), null)
})

test('rejects malformed imports, oversize layouts and more than twelve rotating optics', () => {
  const good = board(source(0, 1, 'E', 1), receiver(3, 1, 1))
  assert.equal(Optics.validate(good), null)
  const oversized = { ...good, w: 10, h: 8, tiles: [...good.tiles] }
  for (let i = 0; i < 13; i++) oversized.tiles.push(mirror(i % 10, 4 + Math.floor(i / 10), 0))
  const bad = [null, [], { ...good, w: 11 }, { ...good, w: 3 }, { ...good, h: 9 },
    { ...good, h: 3.1 }, { ...good, tiles: {} }, board({}), board(null), board(),
    board(source(1, 1, 'E', 1)), board(receiver(1, 1, 1)), oversized]
  for (const tile of [mirror(1.1, 1, 0), mirror(1, -1, 0), mirror(4, 1, 0),
    mirror(1, 1, 2), mirror(1, 1, 0, 'false'), source(1, 1, 'NE', 1), source(1, 1, 'E', 8),
    receiver(1, 1, 0), receiver(1, 1, '1'), wall(3, 1), { type: 'unknown', x: 1, y: 1 }]) {
    bad.push({ ...good, tiles: [...good.tiles, tile] })
  }
  for (const level of bad) assert.match(Optics.validate(level), /[\u4e00-\u9fff]/u)
  oversized.tiles.at(-1).fixed = true
  assert.equal(Optics.validate(oversized), null)
})
