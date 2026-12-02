import assert from 'node:assert/strict';
import { invoke } from './cli.mjs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { Lexicon } from '../metric-lexicon.mjs';

const dict = fileURLToPath(new URL('../examples/studio.tsv', import.meta.url));
const batch = input => invoke(['batch', '--lexicon', dict, '--queries', '-'], input);

test('V2 rejects duplicate batch keys including escaped spellings without partial results', async () => {
  const valid = '{"word":"青磁","radius":0}\n';
  for (const [field, duplicate] of [
    ['radius', '{"word":"青磁","radius":0,"radius":1}'],
    ['radius', String.raw`{"word":"青磁","radius":0,"\u0072adius":1}`],
    ['word', '{"word":"青磁","radius":0,"word":"青瓷"}'],
  ]) {
    const result = await batch(valid + duplicate + '\n');
    assert.equal(result.status, 2);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, new RegExp(`line 2.*duplicate.*${field}`));
  }
});

test('V2 accepts quoted field-like text in request values', async () => {
  const word = '{"radius":1,"word":"x"}';
  const result = await batch(JSON.stringify({ word, radius: 0 }) + '\n');
  assert.equal(result.status, 0, result.stderr);
  assert.equal(JSON.parse(result.stdout).query.word, word);
});

test('V2 retains an entire boundary tie with one-grapheme ZWJ witnesses', () => {
  const rows = '\ufeffcafe\u0301\t7\rcafé\t2\r\n🧑🏻‍🔬\t4\n🧑🏿‍🔬\t4\nﬀ\t6\nff\t6';
  const model = Lexicon.fromTsv(rows);
  const accent = model.query('café', { radius: 0 }).matches[0];
  assert.equal(accent.frequency, 9);
  assert.deepEqual(accent.aliases, [{ spelling: 'cafe\u0301', frequency: 7 }, { spelling: 'café', frequency: 2 }]);
  assert.deepEqual(model.query('ﬀ', { radius: 0 }).matches.map(hit => hit.term), ['ﬀ']);
  const result = model.query('🧑🏽‍🔬', { radius: 1, limit: 1 });
  assert.equal(result.query.graphemes, 1);
  assert.deepEqual(result.matches.map(hit => hit.term), ['ﬀ']);
  const tied = model.query('🧑🏽‍🔬', { radius: 1, limit: 2 });
  assert.deepEqual(tied.matches.map(hit => [hit.term, hit.rank, hit.tieSize]), [['ﬀ', 1, 1], ['🧑🏻‍🔬', 2, 2], ['🧑🏿‍🔬', 2, 2]]);
  for (const { term, edits } of tied.matches.slice(1)) {
    assert.deepEqual(edits, [{ op: 'replace', at: 0, from: '🧑🏽‍🔬', to: term }]);
  }
});
