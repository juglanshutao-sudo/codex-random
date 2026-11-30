const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const Wif = require('../wif.js');
const draft = {
  name: '河岸・夜織',
  threading: [2, 1, 0],
  treadling: [3, 1, 2],
  tieup: [
    [true, false, false, true],
    [false, true, false, false],
    [false, false, false, false],
    [true, false, true, false],
  ],
  warp: '#007fff',
  weft: '#ff0000',
};

// This independent fixture numbers warp ends from the right and picks from
// the top. Its asymmetric shape makes either accidental reversal visible.
const fixture = `[WIF]
Version=1.1
Date=April 20, 1997
Developers=wif@mhsoft.com
Source Program=Interchange fixture

[CONTENTS]
TEXT=true
WEAVING=true
WARP=true
WEFT=true
COLOR PALETTE=true
COLOR TABLE=true
THREADING=true
TIEUP=true
TREADLING=true

[TEXT]
Title=河岸・夜織

[WEAVING]
Shafts=4
Treadles=4
Rising Shed=true

[WARP]
Threads=3
Color=2

[WEFT]
Threads=3
Color=1

[COLOR PALETTE]
Entries=2
Form=RGB
Range=0,65535

[COLOR TABLE]
1=65535,0,0
2=0,32639,65535

[THREADING]
2=2
1=1
3=3

[TIEUP]
1=1,4
2=2
4=1,3

[TREADLING]
1=4
3=3
2=2
`;

test('imports a one-based, 16-bit RGB fixture with a sparse tie-up', () => {
  assert.deepEqual(Wif.parse('\uFEFF' + fixture.replaceAll('\n', '\r\n')), draft);
});

test('exports the draft orientation, tie-up and title used by other WIF readers', () => {
  const file = Wif.stringify(draft);
  assert.ok(file.startsWith('[WIF]\r\nVersion=1.1\r\n'));
  const output = file.replaceAll('\r', '');
  const section = (key) => output.split('[' + key + ']\n')[1].split(/\n\[/)[0];
  assert.match(section('WIF'), /^Version=1\.1$/m);
  assert.match(section('TEXT'), /^Title=河岸・夜織$/m);
  assert.match(section('THREADING'), /^1=1\n2=2\n3=3$/m);
  assert.match(section('TREADLING'), /^1=4\n2=2\n3=3$/m);
  assert.match(section('TIEUP'), /^1=1,4$/m);
  assert.match(section('TIEUP'), /^4=1,3$/m);
  assert.doesNotMatch(section('TIEUP'), /^3=/m);
  assert.deepEqual(Wif.parse(output), draft);
});

test('copes with a shared yarn color and an entirely untied loom', () => {
  const blank = {
    ...draft,
    name: '朝 = 暮;🧵',
    tieup: draft.tieup.map(() => [false, false, false, false]),
    weft: draft.warp,
  };
  assert.deepEqual(Wif.parse(Wif.stringify(blank)), blank);
});

test('uses the indexed palette color for legacy RGB tails and per-end overrides', () => {
  const withTail = fixture.replace('Color=2', 'Color=2,255,255,255') +
    '\n[WARP COLORS]\n1=2,255,255,255\n2=2\n3=2\n';
  assert.deepEqual(Wif.parse(withTail), draft);
  const allOverride = withTail.replace('1=2,255,255,255\n2=2\n3=2', '1=1\n2=1\n3=1');
  assert.equal(Wif.parse(allOverride).warp, '#ff0000');
});

test('uses readable defaults only when a direction has no color assignment', () => {
  const structureOnly = fixture.replace('Title=河岸・夜織', '').replaceAll(/Color=\d/g, '');
  const imported = Wif.parse(structureOnly);
  assert.equal(imported.name, '导入织样');
  assert.equal(imported.warp, '#000000');
  assert.equal(imported.weft, '#ffffff');
  assert.throws(() => Wif.parse(fixture.replace('Color=2', 'Color=3')), /颜色/);
});

test('accepts two-shaft looms, common boolean forms and explicitly unused treadles', () => {
  const twoShafts = fixture.replace('Shafts=4', 'Shafts=2').replace('Rising Shed=true', 'Rising Shed=ON')
    .replace('2=2\n1=1\n3=3', '2=2\n1=1\n3=2')
    .replace('1=1,4\n2=2\n4=1,3', '1=1\n2=2\n3=0\n4=1,2');
  const imported = Wif.parse(twoShafts);
  assert.deepEqual(imported.threading, [1, 1, 0]);
  assert.deepEqual(imported.tieup[2], [false, false, false, false]);
  assert.deepEqual(imported.tieup[3], [true, true, false, false]);
});

test('rejects structures outside the editor without changing their meaning', () => {
  for (const [file, reason] of [
    [fixture.replace('Shafts=4', 'Shafts=5'), /综|綜/],
    [fixture.replace('Rising Shed=true', 'Rising Shed=false'), /开口|開口|沉|降/],
    [fixture + '\n[LIFTPLAN]\n1=1,2\n', /提|升|LIFTPLAN/i],
    [fixture.replace('1=4\n3=3', '1=4,2\n3=3'), /踏/],
    [fixture + '\n[WARP COLORS]\n1=1\n', /多色|颜色|顏色|纱色/],
    [fixture.replace('Threads=3', 'Threads=65'), /64/],
    [fixture.replace('2=2\n1=1\n3=3', '2=2\n3=3'), /穿|经|經/],
    [fixture.replace('2=2\n1=1\n3=3', '2=2\n1=1\n1=2\n3=3'), /重复|重複/],
    [fixture.replace('2=0,32639,65535', '2=0,32639,99999'), /颜色|色|RGB/],
    [fixture.replace('Range=0,65535', 'Range=,65535'), /Range|颜色/],
    [fixture.replace('Form=RGB', 'Form=CMYK'), /RGB/],
    [fixture.replace('1=1,4', '1=0,2'), /绑综/],
    [fixture.replace('WEFT=true', 'WARP COLORS=true\nWEFT=true'), /WARP COLORS/],
  ]) {
    assert.throws(() => Wif.parse(file), reason);
  }
});

test('refuses an invalid model before exporting', () => {
  assert.throws(() => Wif.stringify({ ...draft, threading: [-1] }), /草稿|织稿|织样|格式/);
});

test('works with the browser Loom global as well as CommonJS', () => {
  const browser = vm.createContext({});
  for (const name of ['loom.js', 'wif.js']) {
    const script = readFileSync(path.join(__dirname, '..', name), 'utf8');
    vm.runInContext(script, browser);
  }
  const restored = browser.Wif.parse(browser.Wif.stringify(draft));
  assert.deepEqual(JSON.parse(JSON.stringify(restored)), draft);
});
