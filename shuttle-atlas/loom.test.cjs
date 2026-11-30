const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync, existsSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const script = path.join(__dirname, 'loom.js');
const Loom = existsSync(script) ? require(script) : {};

test('loads through a local classic script without browser services or CommonJS', () => {
  const browser = vm.createContext({});
  assert.ok(existsSync(script), 'the offline weaving engine exists');
  vm.runInContext(readFileSync(script, 'utf8'), browser);
  assert.equal(browser.Loom.PRESETS.length, 6);
});

test('preset grids are valid and yield the paired twill, tabby and basket structures', () => {
  assert.ok(Array.isArray(Loom.PRESETS));
  assert.deepEqual(Loom.PRESETS.map(p => p.id), ['houndstooth', 'herringbone', 'diamond', 'plain', 'basket', 'twill']);
  for (const { draft } of Loom.PRESETS) {
    assert.ok(Loom.validateDraft(draft));
    assert.ok(draft.threading.length >= 8 && draft.threading.length <= 16);
    assert.ok(draft.treadling.length >= 8 && draft.treadling.length <= 16);
  }
  const houndstooth = Loom.PRESETS[0].draft;
  const colors = ['#80372e', '#80372e', '#80372e', '#80372e', '#e8d4b1', '#e8d4b1', '#e8d4b1', '#e8d4b1'];
  assert.deepEqual(houndstooth.warpColors.slice(0, 8), colors);
  assert.deepEqual(houndstooth.weftColors.slice(0, 8), colors);
  const grid = draft => Array.from({length: 4}, (_, y) =>
    Array.from({length: 4}, (_, x) => Loom.isWarpUp(draft, x, y) ? '1' : '0').join(''));
  assert.deepEqual(grid(houndstooth), ['1100', '0110', '0011', '1001']);
  assert.deepEqual(grid(Loom.PRESETS[3].draft), ['1010', '0101', '1010', '0101']);
  assert.deepEqual(grid(Loom.PRESETS[4].draft), ['1100', '1100', '0011', '0011']);
  assert.equal(Loom.isWarpUp(houndstooth, -1, -1), Loom.isWarpUp(houndstooth, 7, 7));
  assert.equal(Loom.isWarpUp(houndstooth, 18, 17), true);
});

function rectangularDraft() {
  return {
    threading: [0, 1, 2, 1, 1],
    treadling: [0, 0, 1, 0],
    tieup: [
      [true, false, false, true],
      [false, true, true, false],
      [false, false, false, false],
      [false, false, false, false]
    ],
    warpColors: Array(5).fill('#334455'),
    weftColors: Array(4).fill('#aabbcc')
  };
}

test('floats follow the yarn across the repeat boundary, including yarn that never binds', () => {
  const draft = rectangularDraft();
  assert.deepEqual(Loom.stats(draft), {warpFloat: 3, weftFloat: 4});
  draft.tieup[1][0] = true;
  assert.equal(Loom.stats(draft).warpFloat, Infinity);
  draft.tieup[0].fill(false);
  assert.deepEqual(Loom.stats(draft), {warpFloat: 1, weftFloat: Infinity});
});

test('draft validation protects all matrix and thread indices, colors and sizes', () => {
  const draft = rectangularDraft();
  assert.equal(Loom.validateDraft(draft), true);
  for (const invalid of [null, {}, {...draft, threading: [0, 1, 2, 3, 4]},
    {...draft, weftColors: ['#abc']}, {...draft, warpColors: Array(5)},
    {...draft, tieup: draft.tieup.map(row => row.map(Number))},
    {...draft, threading: Array(34).fill(0), warpColors: Array(34).fill('#000000')}]) {
    assert.equal(Loom.validateDraft(invalid), false);
  }
  assert.throws(() => Loom.toWIF({}), /织谱/);
});

const external = `[wif]
Version=1.1
[text]
Title=色样; A=B
[weaving]
Shafts=4
Treadles=3
Rising Shed=on ; jack loom
[warp]
Threads=3
Color=2,1000,500,0
[weft]
Threads=2
Color=1
[color palette]
Range=0,1000
Entries=2
[color table]
2=1000,500,0
1=0,0,1000
[warp colors]
2=1
[threading]
3=2
2=1
1=4
[tieup]
2=0
1=4,1
[treadling]
1=1
2=3
`;

test('reads a third-party-style WIF with case, BOM, out-of-order rows, color range and sparse overrides', () => {
  const {draft, title} = Loom.fromWIF('\uFEFF' + external.replaceAll('\n', '\r\n'));
  assert.equal(title, '色样; A=B');
  assert.deepEqual(draft.threading, [3, 0, 1]);
  assert.deepEqual(draft.treadling, [0, 2]);
  assert.deepEqual(draft.tieup[0], [true, false, false, true]);
  assert.deepEqual(draft.tieup.slice(1), Array(3).fill([false, false, false, false]));
  assert.deepEqual(draft.warpColors, ['#ff8000', '#0000ff', '#ff8000']);
  assert.deepEqual(draft.weftColors, ['#0000ff', '#0000ff']);
});

test('WIF export preserves draft edits, blank tie-up columns, yarn colors and Unicode titles', () => {
  for (const {title, draft} of [...Loom.PRESETS, {title: '织样 · A=B', draft: rectangularDraft()}]) {
    const file = Loom.toWIF(draft, title);
    assert.ok(file.startsWith('[WIF]\r\nVersion=1.1\r\n'));
    assert.deepEqual(Loom.fromWIF(file), {draft, title});
  }
  const file = Loom.toWIF(rectangularDraft(), 'A\n[WEAVING]\rB');
  assert.equal(Loom.fromWIF(file).title, 'A [WEAVING] B');
});

test('reads compatible direct-lift drafts as treadles and ties', () => {
  const lift = external.split('[tieup]')[0].replace('Treadles=3', 'Treadles=0') + '[liftplan]\n1=1,4\n2=0\n';
  const {draft} = Loom.fromWIF(lift);
  assert.equal(Loom.isWarpUp(draft, 0, 0), true);
  assert.equal(Loom.isWarpUp(draft, 1, 0), true);
  assert.equal(Loom.isWarpUp(draft, 2, 0), false);
  assert.equal(Loom.isWarpUp(draft, 0, 1), false);
});

test('provides Chinese errors for unrepresentable controls and incorrectly declared data', () => {
  const invalid = [
    ['not a WIF', /WIF/],
    [external.replace('Shafts=4', 'Shafts=8'), /综/],
    [external.replace('Rising Shed=on', 'Rising Shed=no'), /升综/],
    [external.replace('Threads=3', 'Threads=33'), /32/],
    [external.replace('3=2\n2=1', '3=2,3\n2=1'), /穿综/],
    [external.replace('1=4\n[tieup]', '[tieup]'), /穿综/],
    [external.replace('2=3\n', '2=2,3\n'), /踏板/],
    [external.replace('2=3\n', '3=3\n'), /范围|数量/],
    [external.replace('2=1\n[threading]', '2=9\n[threading]'), /颜色|色号/],
    [external.replace('Range=0,1000', 'Range=9,2'), /范围/]
  ];
  for (const [file, reason] of invalid) assert.throws(() => Loom.fromWIF(file), reason);
});

test('wraps weft floats at the selvage of the repeat and allows the 32-thread limit', () => {
  const draft = rectangularDraft();
  draft.threading = [1, 1, 0, 1, 2];
  assert.deepEqual(Loom.stats(draft), {warpFloat: 3, weftFloat: 4});
  draft.threading = Array.from({length: 32}, (_, i) => i % 4);
  draft.warpColors = Array(32).fill('#2a4b6c');
  assert.ok(Loom.validateDraft(draft));
  assert.deepEqual(Loom.fromWIF(Loom.toWIF(draft, '长循环')).draft, draft);
});

test('direct lift imports reuse equal shaft sets, and reject a fifth unique shed', () => {
  let lift = external.split('[tieup]')[0].replace('Treadles=3', 'Treadles=0')
    .replace('Threads=2', 'Threads=6') + '[liftplan]\n1=1,4\n2=4,1\n3=2\n4=3\n5=0\n6=4,1\n';
  const {draft} = Loom.fromWIF(lift);
  assert.deepEqual(draft.treadling, [0, 0, 1, 2, 3, 0]);
  lift = lift.replace('6=4,1', '6=4');
  assert.throws(() => Loom.fromWIF(lift), /四种踏板/);
});

test('a draft without yarn colors receives two contrasting yarn colors', () => {
  const uncolored = external.replace(/Color=.*\n/g, '')
    .replace(/\[color palette\][\s\S]*?\[threading\]/, '[threading]');
  const {draft} = Loom.fromWIF(uncolored);
  assert.equal(draft.warpColors.length, 3);
  assert.equal(draft.weftColors.length, 2);
  assert.notEqual(draft.warpColors[0], draft.weftColors[0]);
  assert.ok(Loom.validateDraft(draft));
});
