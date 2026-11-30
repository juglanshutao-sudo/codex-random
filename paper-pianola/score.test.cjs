const test = require('node:test');
const assert = require('node:assert/strict');
const { ROWS, PRESETS, newScore, blankScore, validate, createHistory } = require('./score.js');

test('all three library strips load as independent playable four-bar scores', () => {
  assert.deepEqual(PRESETS.map(preset => preset.id), ['night-train', 'rain', 'kite']);
  assert.deepEqual(ROWS, ['C4','D4','E4','F4','G4','A4','B4','C5','D5','E5','F5','G5','A5','B5','C6']);
  const arrangements = new Set();
  for (const preset of PRESETS) {
    const strip = newScore(preset.id);
    const saved = validate(strip);
    assert.equal(strip.title, preset.title);
    assert.equal(strip.bpm, preset.bpm);
    assert.equal(strip.steps.length, 32);
    assert.ok(strip.steps.some(step => step.length > 1));
    assert.ok(strip.steps.some(step => step.length === 0));
    arrangements.add(JSON.stringify(strip.steps));
    strip.steps[0].push(14);
    assert.deepEqual(newScore(preset.id), saved);
  }
  assert.equal(arrangements.size, 3);
  assert.throws(() => newScore('missing'));
});

test('blank paper has independent empty columns and validates at both tempo limits', () => {
  const blank = blankScore();
  assert.deepEqual(blank.steps, Array.from({ length: 32 }, () => []));
  blank.steps[0].push(0);
  assert.deepEqual(blank.steps[1], []);
  for (const bpm of [50, 180]) assert.equal(validate({ ...blank, bpm }).bpm, bpm);
});

test('validation clones and normalizes equivalent holes and trims titles', () => {
  const input = blankScore();
  input.title = '  小雨  ';
  input.steps[3] = [14, 0, 14, 7];
  const normalized = validate(input);
  assert.equal(normalized.title, '小雨');
  assert.deepEqual(normalized.steps[3], [0, 7, 14]);
  input.steps[3].splice(0);
  assert.deepEqual(normalized.steps[3], [0, 7, 14]);
});

test('invalid saved scores fail before they enter history', () => {
  const score = blankScore();
  for (const bad of [null, {}, ...[49, 181, NaN, '90'].map(bpm => ({...score, bpm})),
    {...score, title: '纸'.repeat(41)}, {...score, steps: []}, {...score, steps: Array(32)}]) {
    assert.throws(() => validate(bad));
  }
  for (const badStep of [null, [15], [-1], [0.5], ['2'], Array(2)]) {
    const bad = blankScore();
    bad.steps[31] = badStep;
    assert.throws(() => validate(bad));
  }
});

test('undo and redo cover the first edit, whole-score replacement, and the final edit', () => {
  const initial = blankScore();
  const history = createHistory(initial);
  assert.equal(history.undo(), false);
  assert.equal(history.toggle(31, 14), true);
  const lastHole = history.score;
  assert.deepEqual(lastHole.steps[31], [14]);
  assert.equal(history.replace(newScore('rain')), true);
  assert.equal(history.canUndo, true);
  assert.equal(history.undo(), true);
  assert.deepEqual(history.score, lastHole);
  assert.equal(history.undo(), true);
  assert.deepEqual(history.score, initial);
  assert.equal(history.canUndo, false);
  assert.equal(history.redo(), true);
  assert.equal(history.redo(), true);
  assert.deepEqual(history.score, newScore('rain'));
  assert.equal(history.redo(), false);
});

test('equivalent and rejected replacements preserve redo, and a new edit branches history', () => {
  const history = createHistory(blankScore());
  history.toggle(3, 0);
  history.toggle(3, 14);
  history.undo();
  const equivalent = history.score;
  equivalent.steps[3].push(0);
  assert.equal(history.replace(equivalent), false);
  assert.throws(() => history.toggle(32, 1));
  assert.throws(() => history.toggle(-1, 1));
  assert.throws(() => history.toggle(1, 15));
  assert.throws(() => history.replace({ ...equivalent, bpm: 0 }));
  assert.equal(history.canRedo, true);
  assert.deepEqual(history.score.steps[3], [0]);
  history.toggle(3, 0);
  assert.deepEqual(history.score.steps[3], []);
  assert.equal(history.canRedo, false);
});

test('outside changes to history snapshots or source objects cannot bypass undo', () => {
  const initial = blankScore();
  const history = createHistory(initial);
  initial.steps[1].push(3);
  history.score.steps[1].push(2);
  assert.deepEqual(history.score.steps[1], []);
  const saved = newScore('kite');
  const before = JSON.stringify(saved);
  history.replace(saved);
  saved.steps[0].splice(0);
  assert.equal(JSON.stringify(history.score), before);
});
