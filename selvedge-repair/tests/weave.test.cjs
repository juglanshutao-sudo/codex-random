const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const vm = require('node:vm');
const modulePath = path.join(__dirname, '..', 'weave.js');
const Weave = require(modulePath);

function fixture() {
  return {
    id: 'linen', name: '平纹', en: 'Linen', description: 'Test draft',
    threading: [0, 1, 2, 3, 0, 1, 2, 3],
    treadling: [0, 1, 2, 3, 0, 1, 2, 3],
    tieup: [[true, false, true, false], [false, true, false, true],
      [true, false, true, false], [false, true, false, true]],
    warpColors: ['#225588', '#eecc99'], weftColors: ['#eecc99', '#aa5522'],
    warpOrder: [0, 0, 0, 0, 1, 1, 1, 1], weftOrder: [1, 0, 1, 0, 1, 0, 1, 0],
  };
}

test('six unique presets are complete drafts and every yarn is bound', () => {
  assert.equal(Weave.presets.length, 6);
  assert.equal(new Set(Weave.presets.map(p => p.id)).size, 6);
  for (const draft of Weave.presets) {
    assert.ok(Weave.validDraft(draft), draft.id);
    const {warp, weft} = Weave.floatStats(draft);
    assert.ok(warp > 0 && warp < 8 && weft > 0 && weft < 8, draft.id);
  }
});

test('classic script exposes the same API without a package loader', () => {
  const window = {};
  vm.runInNewContext(fs.readFileSync(modulePath, 'utf8'), {window});
  assert.equal(window.Weave.presets[0].id, 'ridge-herringbone');
});

test('validation rejects bad shapes, sparse arrays, colors and yarn indexes', () => {
  assert.equal(Weave.validDraft(fixture()), true);
  for (const value of [null, undefined, 'linen', [], {}, {id: 5}]) {
    assert.equal(Weave.validDraft(value), false);
  }
  for (const change of [
    d => { d.threading = [0]; }, d => { delete d.threading[2]; },
    d => { d.treadling[0] = 4; }, d => { d.threading[1] = -1; },
    d => { d.tieup[3][3] = 1; }, d => { d.tieup[2].push(true); },
    d => { d.warpColors[0] = 'red'; }, d => { d.weftColors = []; },
    d => { d.weftOrder[3] = 2; }, d => { d.warpOrder[0] = 0.5; },
    d => { d.en = null; }, d => { d.name = ''; },
  ]) {
    const draft = fixture();
    change(draft);
    assert.equal(Weave.validDraft(draft), false);
  }
});

test('cloning isolates nested tie-up rows, sequences and yarn palettes', () => {
  const original = fixture();
  const draft = Weave.cloneDraft(original);
  assert.deepEqual(original, draft);
  draft.tieup[0][0] = false;
  draft.warpOrder[0] = 1;
  draft.warpColors[0] = '#ffffff';
  draft.threading[0] = 2;
  assert.deepEqual(original, fixture());
});

test('drawdown follows threading and active treadle, wrapping across repeats', () => {
  const draft = fixture();
  draft.treadling[1] = 2;
  draft.threading[4] = 3;
  draft.tieup[2] = [false, false, false, true];
  assert.equal(Weave.warpOnTop(draft, 4, 1), true);
  assert.equal(Weave.warpOnTop(draft, 0, 1), false);
  assert.equal(Weave.warpOnTop(draft, 12, 9), true);
  assert.equal(Weave.warpOnTop(draft, -4, -7), true);
});

test('face floats measure picks along warp and ends along weft through a repeat seam', () => {
  const draft = fixture();
  assert.deepEqual(Weave.floatStats(draft), {warp: 1, weft: 1});
  draft.treadling = [0, 0, 1, 0, 1, 0, 1, 0];
  assert.deepEqual(Weave.floatStats(draft), {warp: 3, weft: 1});
  draft.threading = [0, 0, 0, 1, 0, 1, 1, 0];
  assert.deepEqual(Weave.floatStats(draft), {warp: 3, weft: 4});
});

test('an unbound yarn is infinite and an entirely hidden face has zero float', () => {
  const draft = fixture();
  draft.tieup = Array.from({length: 4}, () => Array(4).fill(true));
  assert.deepEqual(Weave.floatStats(draft), {warp: Infinity, weft: 0});
  draft.tieup[0].fill(false);
  assert.deepEqual(Weave.floatStats(draft), {warp: 3, weft: Infinity});
});

function parseSections(wif) {
  const sections = {};
  let current;
  for (const line of wif.split(/\r?\n/).filter(Boolean)) {
    if (line.startsWith('[')) {
      current = sections[line.slice(1, -1)] = {};
    } else {
      const [key, value] = line.split('=');
      current[key] = value;
    }
  }
  return sections;
}

test('WIF 1.1 encodes the actual shed and yarn colors in one-based numbering', () => {
  const draft = fixture();
  draft.tieup[0] = [false, false, false, false];
  const text = Weave.toWif(draft);
  assert.ok(text.startsWith('[WIF]\r\nVersion=1.1\r\n'));
  const sections = parseSections(text);
  for (const name of Object.keys(sections).filter(s => s !== 'WIF' && s !== 'CONTENTS')) {
    assert.equal(sections.CONTENTS[name], 'true');
  }
  assert.equal(sections.WEAVING['Rising Shed'], 'true');
  assert.equal(sections.WEAVING.Shafts, '4');
  assert.equal(sections.WEAVING.Treadles, '4');
  assert.equal(sections.WARP.Threads, '8');
  assert.equal(sections.WEFT.Threads, '8');
  assert.equal(sections['COLOR PALETTE'].Entries, '3');
  assert.equal(sections['COLOR PALETTE'].Range, '0,255');
  for (let end = 0; end < 8; ++end) {
    for (let pick = 0; pick < 8; ++pick) {
      const shaft = sections.THREADING[end + 1];
      const treadle = sections.TREADLING[pick + 1];
      const lifted = (sections.TIEUP[treadle] || '0').split(',');
      assert.equal(lifted.includes(shaft), Weave.warpOnTop(draft, end, pick));
    }
  }
  for (const [axis, colors, order] of [
    ['WARP', draft.warpColors, draft.warpOrder],
    ['WEFT', draft.weftColors, draft.weftOrder],
  ]) {
    order.forEach((index, i) => {
      const paletteIndex = sections[axis + ' COLORS'][i + 1];
      const rgb = sections['COLOR TABLE'][paletteIndex].split(',').map(Number);
      const hex = '#' + rgb.map(n => n.toString(16).padStart(2, '0')).join('');
      assert.equal(hex, colors[index]);
    });
  }
});
