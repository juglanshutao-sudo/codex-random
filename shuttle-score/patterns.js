(function () {
  'use strict';

  function preset(fields, rows) {
    const grid = rows.map(row => Object.freeze(Array.from(row, Number)));
    return Object.freeze({ ...fields, colors: Object.freeze(fields.colors), grid: Object.freeze(grid) });
  }

  const presets = Object.freeze([
    preset({
      id: 'indigo', name: '靛蓝回声', en: 'Indigo Echo',
      colors: ['#293d58', '#e8dfcd', '#ac6249', '#a7b6bb'],
      structure: 'diamond', tempo: 92, scale: 'pentatonic', voice: 'pluck'
    }, [
      '00011000', '00100100', '01000010', '10011001',
      '10011001', '01000010', '00100100', '00011000'
    ]),
    preset({
      id: 'kiln', name: '窑火斜纹', en: 'Kiln Twill',
      colors: ['#663c35', '#f0d9b5', '#c57840', '#c3a590'],
      structure: 'twill', tempo: 114, scale: 'dorian', voice: 'mallet'
    }, [
      '10001000', '01000100', '00100010', '00010001',
      '10001010', '01000101', '10100010', '01010001'
    ]),
    preset({
      id: 'lichen', name: '苔石方格', en: 'Lichen Check',
      colors: ['#405545', '#e7e4cc', '#b09c50', '#a4b5a2'],
      structure: 'block', tempo: 76, scale: 'minor', voice: 'felt'
    }, [
      '11000000', '10000000', '00001100', '00001000',
      '00110000', '00100000', '00000011', '00000010'
    ]),
    preset({
      id: 'tide', name: '暮潮细浪', en: 'Evening Tide',
      colors: ['#344859', '#e6e1d6', '#a9798c', '#99b5b4'],
      structure: 'wave', tempo: 102, scale: 'pentatonic', voice: 'mallet'
    }, [
      '00100000', '01010000', '10001000', '00000101',
      '00100010', '01010000', '10001000', '00000101'
    ])
  ]);

  function clone(pattern) {
    return {
      id: pattern.id, name: pattern.name, en: pattern.en,
      grid: pattern.grid.map(row => row.slice()), colors: pattern.colors.slice(),
      structure: pattern.structure, tempo: pattern.tempo, scale: pattern.scale, voice: pattern.voice
    };
  }

  const fields = Object.keys(presets[0]);
  const structures = ['diamond', 'twill', 'block', 'wave'];
  const scales = ['pentatonic', 'minor', 'dorian'];
  const voices = ['pluck', 'mallet', 'felt'];
  const forbiddenText = /[<>\u0000-\u001f\u007f-\u009f\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff]/u;

  function validLabel(value) {
    return typeof value === 'string' && value.length <= 160 && value.trim().length > 0
      && Array.from(value.trim()).length <= 80 && !forbiddenText.test(value);
  }

  function fixedArray(value, length, validItem) {
    if (!Array.isArray(value) || value.length !== length) return false;
    for (let index = 0; index < length; index += 1) {
      if (!Object.hasOwn(value, index) || !validItem(value[index])) return false;
    }
    return true;
  }

  function normalize(value) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null;
    if (!fields.every(field => Object.hasOwn(value, field))) return null;
    const { id, name, en, grid, colors, structure, tempo, scale, voice } = value;
    if (typeof id !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,63}$/i.test(id)
      || Object.hasOwn(Object.prototype, id) || id === 'prototype') return null;
    if (!validLabel(name) || !validLabel(en)) return null;
    if (!fixedArray(grid, 8, row => fixedArray(row, 8, cell => cell === 0 || cell === 1))) return null;
    if (!fixedArray(colors, 4, color => typeof color === 'string' && /^#[a-f0-9]{6}$/i.test(color))) return null;
    if (!structures.includes(structure) || !scales.includes(scale) || !voices.includes(voice)) return null;
    if (!Number.isInteger(tempo) || tempo < 50 || tempo > 160) return null;
    return {
      id, name: name.trim(), en: en.trim(), grid: grid.map(row => row.slice()),
      colors: colors.map(color => color.toLowerCase()), structure, tempo, scale, voice
    };
  }

  function mutate(pattern, rng = Math.random) {
    const next = clone(pattern);
    const row = Math.floor(rng() * 8);
    const col = Math.floor(rng() * 8);
    const grid = next.grid;
    // Rows advance in time. Each motif edit follows the geometry of its weave.
    if (pattern.structure === 'diamond') {
      for (const r of [row, 7 - row]) {
        for (const c of [col, 7 - col]) grid[r][c] ^= 1;
      }
    } else if (pattern.structure === 'block') {
      const top = row - row % 2;
      const left = col - col % 2;
      const fill = 1 - grid[row][col];
      grid[top][left] = grid[top][left + 1] = fill;
      grid[top + 1][left] = grid[top + 1][left + 1] = fill;
    } else {
      const beatShift = pattern.structure === 'twill' ? 2 : 4;
      const pitchShift = pattern.structure === 'twill' ? 2 : 0;
      grid[row][col] ^= 1;
      grid[(row + beatShift) % 8][(col + pitchShift) % 8] ^= 1;
    }
    return next;
  }

  const api = Object.freeze({ presets, normalize, clone, mutate });
  if (typeof window !== 'undefined') window.LoomPatterns = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
