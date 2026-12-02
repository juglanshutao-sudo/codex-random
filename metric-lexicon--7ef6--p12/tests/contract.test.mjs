import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { Lexicon } from '../metric-lexicon.mjs';
import { invoke } from './cli.mjs';

async function ok(args, input) {
  const result = await invoke(args, input);
  assert.equal(result.status, 0, result.stderr);
  return JSON.parse(result.stdout);
}

test('uses actual pivot distance beyond the radius', () => {
  const result = Lexicon.fromTsv('aaa\t1\nbbb\t1').query('bbb', { radius: 0, trace: true });
  assert.deepEqual(result.matches.map(hit => hit.term), ['bbb']);
  assert.equal(result.trace[0].distance, 3);
  assert.equal(result.stats.visitedPivots, 2);
});

test('checks both inclusive edges and skips the out-of-band subtree', () => {
  const result = Lexicon.fromTsv('aaaa\t1\naaab\t1\nabbb\t1\nbbbb\t1').query('aabb', { radius: 1, trace: true });
  assert.deepEqual(result.matches.map(hit => hit.term), ['aaab', 'abbb']);
  assert.deepEqual(result.trace[0].branches.map(b => [b.edge, b.visit]), [[1, true], [3, true], [4, false]]);
  assert.equal(result.stats.visitedPivots, 3);
  assert.equal(result.stats.prunedPivots, 1);
});

test('preserves the boundary distance-frequency tie and orders by Unicode scalar', () => {
  const result = Lexicon.fromTsv('𐀀\t5\n\ue000\t5\na\t4\n').query('', { radius: 1, limit: 1 });
  assert.equal(result.stats.totalMatches, 3);
  assert.deepEqual(result.matches.map(hit => [hit.term, hit.rank, hit.tieSize]), [['\ue000', 1, 2], ['𐀀', 1, 2]]);
});

test('aggregates NFC aliases and duplicates and preserves case', () => {
  const result = Lexicon.fromTsv('cafe\u0301\t3\ncafé\t7\ncafé\t1\nCafé\t9').query('cafe\u0301', { radius: 1 });
  assert.deepEqual(result.matches.map(hit => [hit.term, hit.distance, hit.frequency]), [['café', 0, 11], ['Café', 1, 9]]);
  assert.deepEqual(result.matches[0].aliases, [{ spelling: 'cafe\u0301', frequency: 3 }, { spelling: 'café', frequency: 8 }]);
  assert.deepEqual(result.matches[1].edits, [{ op: 'replace', at: 0, from: 'c', to: 'C' }]);
});

test('uses grapheme units and a deterministic script for ambiguous alignments', () => {
  const result = Lexicon.fromTsv('👩‍🔧🇨🇳\t1\naba\t1').query('👩‍💻🇨🇳', { radius: 1 });
  assert.deepEqual(result.matches[0].edits, [{ op: 'replace', at: 0, from: '👩‍💻', to: '👩‍🔧' }]);
  assert.deepEqual(Lexicon.fromTsv('aba\t1').query('bab', { radius: 2 }).matches[0].edits,
    [{ op: 'delete', at: 0, from: 'b' }, { op: 'insert', at: 2, to: 'a' }]);
});

test('rejects invalid TSV and unsupported query parameters', () => {
  for (const data of ['\t0', 'a\t-1', 'a\t01', 'a\t1.2', 'a\t1\t2', 'a\t9007199254740992',
    'a\t9007199254740991\na\t1', 'a\u0000\t1', 'a\ud800\t1']) {
    assert.throws(() => Lexicon.fromTsv(data), /line \d+/);
  }
  const empty = Lexicon.fromTsv('');
  assert.deepEqual(empty.query('', { radius: 0 }).matches, []);
  assert.throws(() => empty.query('a', { radius: -1 }), /radius/);
  assert.throws(() => empty.query('a', { radius: 1, limit: 0 }), /limit/);
  assert.throws(() => empty.query('\ud800', { radius: 1 }), /query/);
});

test('CLI help and snapshot workflow load the same model and reject malformed files', async t => {
  const dir = mkdtempSync(join(tmpdir(), 'lexicon-test-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const dict = join(dir, 'words.tsv');
  const snapshot = join(dir, 'model.json');
  const corrupt = join(dir, 'corrupt.json');
  writeFileSync(dict, '\ufeffaaaa\t2\r\naaab\t1\r\nabbb\t1\r\ncafe\u0301\t7\r\ncafé\t8\r\n');
  const help = await invoke(['--help']);
  assert.equal(help.status, 0, help.stderr);
  assert.match(help.stdout, /batch/);
  const build = await ok(['build', '--lexicon', dict, '--output', snapshot]);
  assert.equal(build.uniqueTerms, 4);
  const args = ['--word', 'aabb', '--radius', '1', '--limit', '1', '--trace'];
  const direct = await ok(['query', '--lexicon', dict, ...args]);
  assert.deepEqual(await ok(['query', '--index', snapshot, ...args]), direct);
  const batch = await invoke(['batch', '--index', snapshot, '--queries', '-'], '{"word":"aabb","radius":1,"limit":1,"trace":true}\n{"word":"café","radius":0}\n');
  assert.equal(batch.status, 0, batch.stderr);
  const [first, second] = batch.stdout.trim().split('\n').map(JSON.parse);
  assert.deepEqual(first, direct);
  assert.equal(second.matches[0].frequency, 15);
  const unchanged = readFileSync(snapshot, 'utf8');
  assert.notEqual((await invoke(['build', '--lexicon', dict, '--output', snapshot])).status, 0);
  assert.equal(readFileSync(snapshot, 'utf8'), unchanged);
  const doc = JSON.parse(unchanged);
  doc.policy.icu = '0';
  writeFileSync(corrupt, JSON.stringify(doc));
  assert.match((await invoke(['query', '--index', corrupt, ...args])).stderr, /policy/);
  doc.policy.icu = process.versions.icu;
  doc.entries[0].aliases[0].spelling = 'unrelated';
  writeFileSync(corrupt, JSON.stringify(doc));
  assert.match((await invoke(['query', '--index', corrupt, ...args])).stderr, /alias/);
  writeFileSync(dict, Buffer.from([0xc3, 0x28, 0x09, 0x31]));
  assert.match((await invoke(['query', '--lexicon', dict, ...args])).stderr, /UTF-8/);
  assert.match((await invoke(['query', '--index', snapshot, '--word', 'a', '--radius', '1e1'])).stderr, /radius/);
  assert.match((await invoke(['query', '--index', snapshot, '--lexicon', dict, ...args])).stderr, /exactly one/);
  const invalidBatch = await invoke(['batch', '--index', snapshot, '--queries', '-'], '{"word":"aabb","radius":1}\n{"word":"a","radius":-1}\n');
  assert.notEqual(invalidBatch.status, 0);
  assert.equal(invalidBatch.stdout, '');
  assert.match(invalidBatch.stderr, /line 2/);
});
