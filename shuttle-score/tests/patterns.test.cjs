'use strict';

const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { runInNewContext } = require('node:vm');

const filename = join(__dirname, '..', 'patterns.js');
const api = () => require(filename);

function sample() {
  return {
    id: 'draft-1', name: '朝霧 · 綿 🧵', en: 'Morning Mist', colors: ['#102938', '#eee0ac', '#a75439', '#a0b5c0'],
    grid: Array.from({ length: 8 }, () => Array(8).fill(0)), structure: 'wave',
    tempo: 93, scale: 'minor', voice: 'felt'
  };
}

test('a standalone classic script registers the API on window', () => {
  const context = { window: {} };
  runInNewContext(readFileSync(filename, 'utf8'), context);
  assert.equal(context.window.LoomPatterns.presets[0].id, 'indigo');
  assert.equal(typeof context.window.LoomPatterns.mutate, 'function');
});

test('four distinct woven scores have playable grids and survive storage round trips', () => {
  const { presets, normalize } = api();
  assert.deepEqual([presets[0].id, presets[0].name, presets[0].en], ['indigo', '靛蓝回声', 'Indigo Echo']);
  assert.equal(presets.length, 4);
  assert.equal(new Set(presets.map(p => p.id)).size, 4);
  assert.equal(new Set(presets.map(p => p.structure)).size, 4);
  for (const pattern of presets) {
    assert.deepEqual(normalize(JSON.parse(JSON.stringify(pattern))), pattern);
    assert.equal(pattern.grid.length, 8);
    assert.ok(pattern.grid.every(row => row.length === 8 && row.every(value => value === 0 || value === 1)));
    assert.ok(pattern.grid.flat().includes(1));
    assert.ok(pattern.grid.flat().includes(0));
  }
});

test('validation retains custom Unicode names and copies only supported fields', () => {
  const input = sample();
  input.colors[0] = '#AABBCC';
  const foreignKeys = JSON.parse('{"__proto__":{"extra":true},"storageVersion":1}');
  const normalized = api().normalize({ ...input, ...foreignKeys });
  assert.deepEqual(normalized, { ...input, colors: ['#aabbcc', ...input.colors.slice(1)] });
  assert.equal(Object.hasOwn(normalized, '__proto__'), false);
  normalized.grid[0][0] = 1;
  normalized.colors[0] = '#000000';
  assert.equal(input.grid[0][0], 0);
  assert.equal(input.colors[0], '#AABBCC');
});

test('malformed, inherited or unsafe saved fields are rejected', () => {
  const { normalize } = api();
  const badFields = {
    id: ['__proto__', 'constructor', 'id/123', 'a'.repeat(65)], name: [' ', '名字\u202e', '<img onerror=x>'],
    en: ['x'.repeat(81), '\u0000'], colors: [['red', '#000000', '#eeeeee', '#ffffff'], [], Array(4)],
    grid: [null, [], Array(8), Array(8).fill([1, 1]), Array(8).fill(Array(8)), Array(8).fill(Array(8).fill(true))],
    tempo: [49, 161, 65.5, '100'], structure: ['<twill>'], scale: ['other'], voice: [null]
  };
  for (const [field, values] of Object.entries(badFields)) {
    for (const value of values) assert.equal(normalize({ ...sample(), [field]: value }), null, field);
    const incomplete = sample();
    delete incomplete[field];
    assert.equal(normalize(incomplete), null, field);
  }
  for (const value of [null, 3, [], 'pattern', Object.create(sample())]) assert.equal(normalize(value), null);
});

test('preset constants and successive editable copies remain independent', () => {
  const { clone, presets } = api();
  const preset = presets[0];
  const first = clone(preset);
  const second = clone(preset);
  first.grid[0][0] ^= 1;
  first.colors[0] = '#000000';
  assert.deepEqual(second, preset);
  assert.notDeepEqual(first, preset);
  assert.ok([presets, preset, preset.colors, preset.grid, ...preset.grid].every(Object.isFrozen));
});

test('variation changes a short motif, including on empty and saturated grids', () => {
  const { mutate, presets, normalize } = api();
  const full = sample();
  full.grid.forEach(row => row.fill(1));
  for (const pattern of [...presets, sample(), full]) {
    for (const draw of [0, 0.35, 0.99]) {
      const before = JSON.stringify(pattern);
      const next = mutate(pattern, () => draw);
      const originalNotes = pattern.grid.flat();
      const changed = next.grid.flat().filter((value, i) => value !== originalNotes[i]).length;
      assert.ok(changed > 0 && changed <= 8);
      assert.deepEqual({ ...next, grid: pattern.grid }, pattern);
      assert.deepEqual(normalize(next), next);
      assert.equal(JSON.stringify(pattern), before);
    }
  }
});
