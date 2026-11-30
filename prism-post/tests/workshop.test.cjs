'use strict'

const test = require('node:test')
const assert = require('node:assert/strict')
const campaign = require('../levels.js')
globalThis.Optics = require('../engine.js')
require('../workshop.js')
const { encode, decode } = globalThis.PrismWorkshop

function sample() {
  return {
    w: 4, h: 4, title: '南街回信', brief: '',
    tiles: [
      { x: 0, y: 1, type: 'source', dir: 'E', color: 1 },
      { x: 2, y: 1, type: 'mirror', turn: 1 },
      { x: 2, y: 0, type: 'receiver', color: 1 }
    ]
  }
}

// A version-one record with a one-byte title and arbitrary coordinate/flag pairs.
function record(tileBytes, w = 4, h = 4) {
  return '1.' + Buffer.from([w, h, 1, 0, 0, 65, ...tileBytes]).toString('base64url')
}

test('all campaign optics survive a share link and receive stable custom IDs', () => {
  for (const level of campaign) {
    const share = encode(level)
    assert.match(share, /^1\.[\w-]+$/u)
    const copy = decode(share)
    assert.match(copy.id, /^custom-[a-z0-9]+$/u)
    assert.equal(copy.title, level.title)
    assert.equal(copy.brief, level.brief)
    assert.deepEqual(copy.tiles, [...level.tiles].sort((a, b) => a.y - b.y || a.x - b.x))
    assert.equal(encode({ ...copy, tiles: [...copy.tiles].reverse() }), share)
    assert.equal(decode(encode(copy)).id, copy.id)
    assert.deepEqual([copy.w, copy.h], [level.w, level.h])
  }
})

test('UTF-8 limits count full code points and the brief may be empty or omitted', () => {
  const level = sample()
  const title = '折' + '📮'.repeat(47)
  const brief = '致' + '𠮷'.repeat(179)
  const copy = decode(encode({ ...level, title: title + '末', brief: brief + '尾', w: 10, h: 8 }))
  assert.equal(copy.title, title)
  assert.equal(copy.brief, brief)
  assert.deepEqual([copy.w, copy.h], [10, 8])
  assert.equal(decode(encode(level)).brief, '')
  delete level.brief
  assert.equal(decode(encode(level)).brief, '')
})

test('exports reject unnamed, out-of-bounds, overcrowded, solved, or unsolvable diagrams', () => {
  const level = sample()
  const tooMany = Array.from({ length: 13 }, (_, i) => ({ x: i % 8, y: 2 + (i >> 3), type: 'mirror', turn: 0 }))
  assert.throws(() => encode({ ...level, title: '  ' }))
  assert.throws(() => encode({ ...level, w: 11 }))
  assert.throws(() => encode({ ...level, w: 8, tiles: [...level.tiles, ...tooMany] }))
  level.tiles[1].turn = 0
  assert.throws(() => encode(level), /已点亮/u)
  level.tiles[2].color = 2
  assert.throws(() => encode(level), /没有可行路线/u)
})

test('imports enforce format, bounds and playability before returning a diagram', () => {
  const source = [4, 1]
  const receiver = [2, 33]
  const mirror = [6, 65]
  const tileBytes = [...source, ...receiver, ...mirror]
  assert.equal(decode(record(tileBytes)).title, 'A')
  const tooMany = Array.from({ length: 13 }, (_, i) => [16 + i, 64]).flat()
  for (const invalid of [null, '', '2.abcdefg', '1.///////', '1.' + 'A'.repeat(1600),
    record(tileBytes, 3), record(tileBytes, 4, 9), record([...tileBytes, 9]),
    record([...tileBytes, ...source]), record([...tileBytes, 16, 128]),
    record([...tileBytes, 9, 255]), record([...tileBytes, ...tooMany], 8, 4)]) {
    assert.throws(() => decode(invalid))
  }
  assert.throws(() => decode(record([...source, ...receiver, 6, 64])), /已点亮/u)
  assert.throws(() => decode(record([...source, 2, 34, ...mirror])), /没有可行路线/u)
})
