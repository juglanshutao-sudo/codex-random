const test = require('node:test');
const assert = require('node:assert/strict');
const W = require('../weave.js');
const R = require('../repair-engine.js');

function play(draft, move) {
  if (move.mode === 'tieup') {
    assert.notEqual(draft.tieup[move.column][move.row], move.value);
    draft.tieup[move.column][move.row] = move.value;
  } else {
    assert.equal(move.row, move.value);
    assert.notEqual(draft[move.mode][move.column], move.value);
    draft[move.mode][move.column] = move.value;
  }
}

function solve(draft, mission) {
  let steps = 0;
  for (; steps <= 32; steps++) {
    const before = JSON.stringify(draft);
    const move = R.hint(draft, mission);
    assert.equal(JSON.stringify(draft), before);
    if (!move) break;
    assert.ok(mission.allowed.includes(move.mode));
    assert.ok(move.why.length > 0);
    play(draft, move);
  }
  assert.equal(R.score(draft, mission.target).matches, 64);
  return steps;
}

test('six progressive jobs have recoverable errors, with a single four-cell teaching move first', () => {
  assert.equal(R.missions.length, 6);
  assert.equal(new Set(R.missions.map(m => m.id)).size, 6);
  assert.deepEqual(R.missions[0].allowed, ['threading']);
  R.missions.forEach((m, i) => {
    assert.equal(m.target.id, W.presets[i].id);
    assert.ok(W.validDraft(m.broken));
    assert.ok(m.title && m.brief);
    const initial = R.score(m.broken, m.target);
    assert.equal(initial.total, 64);
    assert.equal(initial.wrong.flat().filter(Boolean).length, 64 - initial.matches);
    assert.ok(initial.matches < 64);
    if (i === 0) assert.equal(initial.matches, 60);
    assert.ok(solve(W.cloneDraft(m.broken), m) <= [1,2,2,2,3,3][i]);
  });
});

test('a re-labelled loom earns a perfect score, irrespective of yarn colors', () => {
  const m = R.missions[5];
  const draft = W.cloneDraft(m.target);
  draft.threading = draft.threading.map(n => (n + 1) % 4);
  draft.tieup = draft.tieup.map(row => [row[3], row[0], row[1], row[2]]);
  draft.warpColors[0] = '#111111';
  assert.equal(R.score(draft, m.target).matches, 64);
  assert.equal(R.hint(draft, m), null);
  draft.threading[0] = (draft.threading[0] + 1) % 4;
  assert.equal(solve(draft, m), 1);
});

test('score reports the exact misplaced intersections in pick/end coordinates', () => {
  const m = R.missions[0];
  const s = R.score(m.broken, m.target);
  for (let pick = 0; pick < 8; pick++) {
    for (let end = 0; end < 8; end++) {
      assert.equal(s.wrong[pick][end],
        W.warpOnTop(m.broken, end, pick) !== W.warpOnTop(m.target, end, pick));
    }
  }
});

test('hints converge after many arbitrary legal edits, including full tie-up inversions', () => {
  let state = 38987;
  function next(n) {
    state = Math.imul(state, 1664525) + 1013904223 >>> 0;
    return (state >>> 11) % n;
  }
  for (const m of R.missions) {
    if (m.allowed.includes('tieup')) {
      const inverse = W.cloneDraft(m.target);
      inverse.tieup = inverse.tieup.map(row => row.map(v => !v));
      assert.ok(solve(inverse, m) <= 16);
    }
    for (let run = 0; run < 12; run++) {
      const d = W.cloneDraft(m.broken);
      for (let step = 0; step < 30; step++) {
        const mode = m.allowed[next(m.allowed.length)];
        if (mode === 'tieup') {
          const t = next(4), s = next(4);
          d.tieup[t][s] = !d.tieup[t][s];
        } else d[mode][next(8)] = next(4);
      }
      assert.ok(solve(d, m) <= 32);
    }
  }
});

test('a duplicate treadle may replace the recorded one after another error is repaired', () => {
  const m = R.missions[1];
  const draft = W.cloneDraft(m.target);
  // Treadles 1 and 3 lift the same shafts on this plain-weave loom.
  draft.treadling[0] = 2;
  draft.treadling[4] = 1;
  assert.equal(solve(draft, m), 1);
  assert.equal(draft.treadling[0], 2);
});

test('daily commissions are deterministic, isolated, varied and require multiple repairs', () => {
  const shapes = new Set();
  for (let day = 1; day <= 31; day++) {
    const key = '2026-10-' + String(day).padStart(2, '0');
    const m = R.daily(key);
    assert.equal(m.id, 'daily-' + key);
    assert.deepEqual(m, R.daily(key));
    assert.ok(W.validDraft(m.broken));
    const steps = solve(W.cloneDraft(m.broken), m);
    assert.ok(steps >= 2 && steps <= 3, key + ': ' + steps);
    shapes.add(m.target.id + JSON.stringify(m.broken.threading) + JSON.stringify(m.broken.tieup));
    m.broken.threading[0] = 42;
    assert.ok(W.validDraft(R.daily(key).broken));
  }
  assert.ok(shapes.size >= 21);
  assert.throws(() => R.daily('2026-02-30'));
});
