const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const loom = require('../engine.js');
const detective = require('../detective.js');

function setOption(draft, kind, position, shaft, value) {
  if (kind === 'tieup') draft.tieup[position][shaft] = value;
  else draft[kind][position] = value;
}

// Independent draft decoding: the expected answer cannot be inferred from the
// detective's comparison matrix or from its case solution metadata.
function crossing(draft, x, y) {
  const shaft = draft.threading[x % draft.threading.length];
  const treadle = draft.treadling[y % draft.treadling.length];
  const warp = draft.tieup[treadle][shaft];
  const color = warp ? draft.warpColors[draft.warpOrder[x % draft.warpOrder.length]] :
    draft.weftColors[draft.weftOrder[y % draft.weftOrder.length]];
  return (warp ? 'warp-' : 'weft-') + color.toLowerCase();
}

test('eight distinct cases cover both yarn directions and all three mechanical controls', () => {
  assert.equal(detective.cases.length, 8);
  assert.equal(new Set(detective.cases.map(item => item.id)).size, 8);
  assert.deepEqual(new Set(detective.cases.map(item => item.kind)),
    new Set(['threading','treadling','tieup','warpOrder','weftOrder']));
  for (const item of detective.cases) {
    for (const key of ['name', 'brief', 'hint', 'explanation']) {
      assert.match(item[key], /[\u3400-\u9fff]/);
    }
  }
});

test('all eight cases differ by one declared change with an observable, uniquely repairable effect', () => {
  for (const item of detective.cases) {
    const {reference, faulty} = detective.createCase(item.id);
    assert.ok(loom.validate(faulty), item.id);
    assert.deepEqual(reference, loom.presets.find(entry => entry.id === item.presetId).draft);
    const exactChange = loom.clone(reference);
    setOption(exactChange, item.kind, item.position, item.shaft, item.wrong);
    assert.deepEqual(exactChange, faulty, item.id);

    const diff = detective.compare(reference, faulty);
    assert.equal(diff.matches, false);
    const {warpPeriod, weftPeriod} = loom.stats(reference);
    assert.equal(diff.cells.length, weftPeriod);
    assert.equal(diff.cells[0].length, warpPeriod);
    let expectedCount = 0;
    for (let y = 0; y < weftPeriod; y++) {
      for (let x = 0; x < warpPeriod; x++) {
        const differs = crossing(reference, x, y) !== crossing(faulty, x, y);
        assert.equal(diff.cells[y][x], differs, item.id);
        expectedCount += Number(differs);
      }
    }
    assert.equal(diff.total, warpPeriod * weftPeriod);
    assert.equal(diff.wrong, expectedCount);
    assert.ok(expectedCount > 0 && expectedCount < diff.total);

    const solutions = [];
    for (const kind of ['threading','treadling','tieup','warpOrder','weftOrder']) {
      for (let position = 0; position < faulty[kind].length; position++) {
        for (let option = 0; option < 4; option++) {
          const candidate = loom.clone(faulty);
          const newValue = kind === 'tieup' ? !candidate.tieup[position][option] : option;
          setOption(candidate, kind, position, option, newValue);
          if (detective.compare(reference, candidate).matches) solutions.push(candidate);
        }
      }
    }
    assert.equal(solutions.length, 1, item.id + ' must have exactly one repair across all five controls');
    assert.deepEqual(solutions[0], reference, item.id);
  }
});

test('case instances isolate attempts from preset data and from later visits', () => {
  const id = detective.cases[0].id;
  const first = detective.createCase(id);
  const next = detective.createCase(id);
  first.faulty.tieup[0].fill(false);
  first.reference.threading[0] = 3;
  assert.deepEqual(detective.createCase(id), next);
  assert.throws(() => detective.createCase('missing'), RangeError);
});

test('the grid uses the smallest joint repeat of the visible colored structure', () => {
  const {reference} = detective.createCase(detective.cases[0].id);
  const one = loom.clone(reference);
  one.tieup.forEach(row => row.fill(true));
  one.warpOrder = [0,1,0,1];
  const other = loom.clone(one);
  other.warpOrder = [0,1,0,0];
  const diff = detective.compare(one, other);
  assert.deepEqual(diff, {matches:false, total:4, wrong:1, cells:[[false,false,false,true]]});
});

test('faces still differ when yarn colors match, and identical hexadecimal colors ignore case', () => {
  const {reference} = detective.createCase(detective.cases[0].id);
  reference.warpColors.fill('#aabbcc');
  reference.weftColors.fill('#aabbcc');
  const working = loom.clone(reference);
  working.warpColors.fill('#AABBCC');
  assert.equal(detective.compare(reference, working).wrong, 0);
  working.tieup[0][0] = !working.tieup[0][0];
  assert.equal(detective.compare(reference, working).wrong, 1);
});

test('the classic-script build exposes the same case book on file://', () => {
  const context = vm.createContext({});
  for (const file of ['../engine.js', '../detective.js']) {
    vm.runInContext(fs.readFileSync(require.resolve(file), 'utf8'), context);
  }
  const book = context.LoomCases;
  const session = book.createCase(book.cases[0].id);
  assert.equal(book.compare(session.reference, session.faulty).matches, false);
});
