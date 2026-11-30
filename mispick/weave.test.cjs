const test = require('node:test');
const assert = require('node:assert/strict');
const { presets, makeDraft, warpUp, floats, exportWIF, importWIF } = require('./weave.js');

const palette = ['#182a39', '#e6d9ac', '#a8472c'];

test('presets are independent 16-thread repeats with distinct drawdowns', () => {
  const patterns = new Set();
  for (const { id } of presets) {
    const draft = makeDraft(id);
    assert.deepEqual([draft.threading, draft.treadling, draft.warp, draft.weft].map(a => a.length), [16, 16, 16, 16]);
    assert.ok(draft.tieup.every(t => t.length === 4 && t.every(v => typeof v === 'boolean')));
    patterns.add(Array.from({ length: 256 }, (_, i) => +warpUp(draft, i % 16, Math.floor(i / 16))).join(''));
    draft.tieup[0][0] = !draft.tieup[0][0];
    assert.notDeepEqual(draft, makeDraft(id));
  }
  assert.equal(patterns.size, 4);
});

test('houndstooth combines a four-and-four colour sequence with 2/2 twill', () => {
  const d = makeDraft();
  assert.deepEqual(d.warp, d.weft);
  assert.equal(new Set(d.warp).size, 3);
  assert.equal(d.warp.filter(color => color === 2).length, 2);
  assert.deepEqual(d.warp.slice(0, 8), [0, 0, 0, 0, 1, 1, 1, 1]);
  assert.deepEqual(floats(d), { warp: 2, weft: 2 });
  assert.equal(warpUp(d, -1, 19), d.tieup[d.treadling[3]][d.threading[15]]);
});

test('basket alternates adjacent groups of two in both directions', () => {
  const d = makeDraft('basket');
  for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) {
    assert.equal(warpUp(d, x, y), (Math.floor(x / 2) + Math.floor(y / 2)) % 2 === 0);
  }
});

test('float lengths wrap the seam and include full unbound repeats', () => {
  const d = makeDraft('basket');
  d.threading.fill(0);
  d.treadling.fill(0);
  d.treadling.fill(2, 3, 14);
  assert.deepEqual(floats(d), { warp: 5, weft: 16 });
  d.tieup = Array.from({ length: 4 }, () => Array(4).fill(false));
  assert.deepEqual(floats(d), { warp: 0, weft: 16 });
});

test('WIF preserves palettes, editable state, empty treadles and unicode titles', () => {
  for (const { id } of presets) {
    const draft = makeDraft(id);
    draft.tieup[3].fill(false);
    const name = '梭织样本 = 02';
    const actual = importWIF(exportWIF(draft, palette, name));
    assert.deepEqual(actual, { draft, palette, name });
  }
});

test('WIF supports 16-bit colour channels, sparse per-thread colours and CRLF', () => {
  const input = exportWIF(makeDraft(), palette, 'sample')
    .replace('Range=0,255', 'Range=0,65535')
    .replace(/(\[COLOR TABLE\]\n)([\s\S]*?)(?=\n\[)/, '$11=65535,65535,65535\n2=0,0,0\n3=123,65535,65535\n')
    .replace(/\[WARP COLORS\][\s\S]*?(?=\n\[)/, '[WARP COLORS]\n2=3\n')
    .replaceAll('\n', '\r\n');
  const restored = importWIF('\uFEFF' + input);
  assert.deepEqual(restored.palette, ['#ffffff', '#000000', '#00ffff']);
  assert.equal(restored.draft.warp[0], 0);
  assert.equal(restored.draft.warp[1], 2);
});

test('unsupported dimensions, liftplans, duplicate keys and invalid yarns are rejected', () => {
  const input = exportWIF(makeDraft(), palette, 'sample');
  for (const broken of [
    input.replace('Shafts=4', 'Shafts=8'),
    input.replace('Threads=16', 'Threads=17'),
    input.replace('Rising Shed=true', 'Rising Shed=false'),
    input + '\n[LIFTPLAN]\n1=1,3',
    input.replace('[THREADING]\n1=1', '[THREADING]\n1=1\n1=2'),
    input.replace('[THREADING]\n1=1', '[THREADING]\n1=1,2'),
    input.replace('[COLOR TABLE]\n1=', '[COLOR TABLE]\n6='),
    input.replace('[TREADLING]\n1=1', '[TREADLING]\n17=1'),
    input.replace('Range=0,255', 'Range=0,8'),
  ]) assert.throws(() => importWIF(broken), Error);
});

function compactWIF(colors) {
  const positions = Array.from({ length: 16 }, (_, i) => (i + 1) + '=' + (i % 4 + 1)).join('\n');
  return [
    '[WIF]', 'Version=1.1', '[WEAVING]', 'Shafts=4', 'Treadles=4', 'Rising Shed=yes',
    '[WARP]', 'Threads=16', 'Color=1,32,64,96',
    '[WEFT]', 'Threads=16', colors === 1 ? 'Color=1' : 'Color=2,255,0,255',
    '[COLOR PALETTE]', 'Range=0,255', 'Entries=' + colors,
    '[COLOR TABLE]', '1=32,64,96', ...(colors === 1 ? [] : ['2=48,96,144']),
    '[TIEUP]', '1=0', '2=1,2', '3=2,3',
    '[THREADING]', positions, '[TREADLING]', positions,
  ].join('\n');
}

test('one- and two-colour WIF files keep their indexed yarn colours in the three-slot editor', () => {
  for (const count of [1, 2]) {
    const { draft, palette: imported } = importWIF(compactWIF(count));
    assert.equal(imported.length, 3);
    assert.equal(imported[0], '#204060');
    if (count === 2) assert.equal(imported[1], '#306090');
    assert.deepEqual(new Set(draft.warp.map(i => imported[i])), new Set(['#204060']));
    assert.deepEqual(new Set(draft.weft.map(i => imported[i])), new Set([count === 1 ? '#204060' : '#306090']));
    assert.deepEqual(draft.tieup, [[false, false, false, false], [true, true, false, false],
      [false, true, true, false], [false, false, false, false]]);
    assert.match(exportWIF(draft, imported, 'test'), /\[TIEUP\]\n1=0\n2=1,2\n3=2,3\n4=0/);
  }
});

test('padded palette entries cannot be referenced by imported yarns, malformed default RGB or tie-ups fail', () => {
  const input = compactWIF(2);
  for (const invalid of [
    input.replace('Color=1,32,64,96', 'Color=3,32,64,96'),
    input.replace('Color=1,32,64,96', 'Color=1,32,64'),
    input.replace('Color=1,32,64,96', 'Color=1,32,64,900'),
    input.replace('Color=1,32,64,96', 'Color=1,32,no,96'),
    input + '\n[WEFT COLORS]\n1=3',
    input.replace('[TIEUP]\n1=0', '[TIEUP]\n1=0,1'),
    input.replace('Entries=2', 'Entries=4'),
  ]) assert.throws(() => importWIF(invalid), Error);
});
