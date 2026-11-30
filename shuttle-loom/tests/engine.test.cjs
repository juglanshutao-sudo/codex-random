const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const engine = require('../engine.js');

test('classic browser and worker scripts expose the same engine without a build step', () => {
  const source = fs.readFileSync(require.resolve('../engine.js'), 'utf8');
  for (const hasWindow of [true, false]) {
    const context = vm.createContext({});
    if (hasWindow) context.window = context;
    vm.runInContext(source, context);
    assert.ok(context.LoomEngine.validate(context.LoomEngine.presets[0].draft));
  }
});

function twill() {
  return {
    threading: [0, 1, 2, 3],
    treadling: [0, 1, 2, 3],
    tieup: [
      [true, true, false, false], [false, true, true, false],
      [false, false, true, true], [true, false, false, true],
    ],
    warpColors: ['#a04030', '#fbeba1', '#697555', '#8c4b32'],
    weftColors: ['#5e40aa', '#e7c9ab', '#6873b2', '#a04030'],
    warpOrder: [0, 1, 2], weftOrder: [0, 1],
  };
}

test('all sample drafts interlace and have four usable yarns in each direction', () => {
  assert.ok(engine.presets.length >= 4);
  assert.equal(new Set(engine.presets.map(sample => sample.id)).size, engine.presets.length);
  assert.equal(engine.presets[0].name, '朱砂斜纹');
  for (const {draft} of engine.presets) {
    assert.ok(engine.validate(draft));
    assert.ok(Number.isFinite(engine.stats(draft).maxWarpFloat));
    assert.ok(Number.isFinite(engine.stats(draft).maxWeftFloat));
    for (const palette of [draft.warpColors, draft.weftColors]) {
      assert.equal(new Set(palette).size, 4);
    }
  }
});

test('drawdown crosses each warp shaft with the active pedal and chooses the face yarn', () => {
  const draft = twill();
  assert.deepEqual(
    draft.treadling.map((_, y) => draft.threading.map((_, x) => Number(engine.isWarpUp(draft, x, y)))),
    [[1,1,0,0],[0,1,1,0],[0,0,1,1],[1,0,0,1]],
  );
  assert.equal(engine.yarnAt(draft, 4, 0), '#fbeba1');
  assert.equal(engine.yarnAt(draft, 7, 5), '#e7c9ab');
  assert.equal(engine.yarnAt(draft, -1, -1), draft.warpColors[2]);
});

test('float limits include reverse-face runs and runs crossing a repeat boundary', () => {
  const draft = twill();
  assert.deepEqual(engine.stats(draft), {
    maxWarpFloat: 2, maxWeftFloat: 2, warpPeriod: 12, weftPeriod: 4,
  });
  draft.tieup = Array.from({length:4}, (_, pedal) =>
    Array.from({length:4}, (_, shaft) => shaft === pedal));
  assert.equal(engine.stats(draft).maxWarpFloat, 3);
  assert.equal(engine.stats(draft).maxWeftFloat, 3);
  for (const row of draft.tieup) row[0] = false;
  assert.equal(engine.stats(draft).maxWarpFloat, Infinity);
  assert.equal(engine.stats(draft).maxWeftFloat, Infinity);
});

test('unbound ends and unbound picks are distinguished', () => {
  const draft = twill();
  draft.tieup.forEach(row => { row[0] = true; row[1] = false; });
  assert.equal(engine.stats(draft).maxWarpFloat, Infinity);
  assert.equal(engine.stats(draft).maxWeftFloat, 3);
  draft.tieup = [[true,true,true,true],[false,false,false,false],
    [false,true,false,true],[false,false,true,true]];
  assert.equal(engine.stats(draft).maxWarpFloat, 3);
  assert.equal(engine.stats(draft).maxWeftFloat, Infinity);
});

test('editing a clone preserves the original until an explicit save', () => {
  const draft = twill();
  const copy = engine.clone(draft);
  assert.deepEqual(copy, draft);
  copy.tieup[0][0] = false;
  copy.warpColors[0] = '#ffffff';
  copy.threading[0] = 3;
  assert.deepEqual(draft, twill());
});

test('rejects corrupted saved drafts, out-of-range indices, and invalid CSS colors', () => {
  for (const bad of [null, {}, [], 'weave']) assert.equal(engine.validate(bad), false);
  for (const [field,value] of [
    ['threading', [0,1,2,4]], ['treadling', [0,1.5,1,2]], ['tieup', [[0,0,0,0]]],
    ['warpOrder', []], ['weftOrder', [4]], ['warpColors', ['rgb(0,0,0)']],
    ['weftColors', ['#ffffff','#000011','#abcdef','red']], ['threading', Array(33).fill(1)],
  ]) {
    assert.equal(engine.validate({...twill(), [field]: value}), false, field);
  }
});

function parseIni(text) {
  const sections = {};
  let current;
  for (const line of text.trim().split(/\r?\n/)) {
    if (!line) continue;
    if (line.startsWith('[')) {
      current = line.slice(1, -1);
      assert.ok(!Object.hasOwn(sections, current), 'duplicate section');
      sections[current] = {};
    } else {
      const eq = line.indexOf('=');
      assert.ok(eq > 0, line);
      sections[current][line.slice(0, eq)] = line.slice(eq + 1);
    }
  }
  return sections;
}

test('WIF round-trips one full colored repeat through real shafts, treadles, and RGB yarns', () => {
  const draft = twill();
  draft.treadling = [3,1,0,2];
  draft.weftOrder = [3,1,2];
  const file = parseIni(engine.toWIF(draft, '墨色\n[WEAVING]\nShafts=444'));
  assert.equal(file.WIF.Version, '1.1');
  assert.equal(file.WEAVING['Rising Shed'].toLowerCase(), 'true');
  assert.equal(file.WEAVING.Shafts, '4');
  assert.equal(file.WEAVING.Treadles, '4');
  assert.equal(file.WARP.Threads, '12');
  assert.equal(file.WEFT.Threads, '12');
  assert.equal(file['COLOR PALETTE'].Range, '0,255');
  assert.equal(file['COLOR PALETTE'].Entries, '7');
  for (const name of Object.keys(file)) {
    if (name !== 'WIF' && name !== 'CONTENTS') assert.equal(file.CONTENTS[name].toLowerCase(), 'true');
  }
  for (let y = 0; y < Number(file.WEFT.Threads); y++) {
    const pedal = file.TREADLING[y+1];
    const shafts = file.TIEUP[pedal].split(',').map(Number);
    for (let x = 0; x < Number(file.WARP.Threads); x++) {
      const warpOnFace = shafts.includes(Number(file.THREADING[x+1]));
      assert.equal(warpOnFace, engine.isWarpUp(draft, x, y));
      const color = warpOnFace ? file['WARP COLORS'][x+1] : file['WEFT COLORS'][y+1];
      const rgb = file['COLOR TABLE'][color].split(',').map(Number);
      assert.equal('#' + rgb.map(v => v.toString(16).padStart(2,'0')).join(''), engine.yarnAt(draft, x, y));
    }
  }
});

test('WIF liftplan agrees with the floor-loom tie-up even when a pick lifts no shafts', () => {
  const draft = twill();
  draft.tieup[2].fill(false);
  draft.weftOrder = [1,0,2];
  const file = parseIni(engine.toWIF(draft, '空踏板'));
  assert.equal(file.TEXT.Title, '空踏板');
  assert.equal(file.CONTENTS.LIFTPLAN, 'true');
  assert.equal(file.TIEUP[3], '0');
  for (let y = 1; y <= 12; y++) {
    assert.equal(file.LIFTPLAN[y], file.TIEUP[file.TREADLING[y]]);
  }
});
