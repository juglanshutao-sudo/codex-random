import assert from 'node:assert/strict';
import { Lexicon } from '../metric-lexicon.mjs';

const terms = Array.from({ length: 512 }, (_, i) => String.fromCodePoint(0x4e00 + i));
const text = terms.map(term => `${term}\t1`).join('\n');
const direct = Lexicon.fromTsv(text);
const reloaded = Lexicon.fromSnapshot(JSON.parse(JSON.stringify(direct.snapshot())));
const cases = [
  { name: 'absent, exact', word: '☂', radius: 0, expected: [], treeVisits: 512 },
  { name: 'present at deepest node, exact', word: terms.at(-1), radius: 0, expected: [terms.at(-1)], treeVisits: 512 },
  { name: 'every term ties at radius one', word: '☂', radius: 1, expected: terms, treeVisits: 512 },
  { name: 'no terms qualify at radius one', word: '☂☀', radius: 1, expected: [], treeVisits: 512 },
];

const report = cases.map(({ name, word, radius, expected, treeVisits }) => {
  const normal = direct.query(word, { radius, limit: 1 });
  const saved = reloaded.query(word, { radius, limit: 1 });
  const traced = direct.query(word, { radius, limit: 1, trace: true });
  assert.deepEqual(saved, normal);
  assert.deepEqual(normal.matches, traced.matches);
  assert.deepEqual(normal.matches.map(hit => hit.term), expected);
  assert.equal(traced.trace.length, treeVisits);
  assert.equal(traced.stats.visitedPivots, treeVisits);
  assert.equal(normal.stats.visitedPivots, radius === 0 ? 0 : treeVisits);
  assert.equal(traced.stats.strategy, 'bk-tree');
  assert.equal(traced.stats.directLookups, 0);
  assert.equal(traced.stats.bypassedPivots, 0);
  assert.equal(normal.stats.strategy, radius === 0 ? 'exact-lookup' : 'bk-tree');
  assert.equal(normal.stats.directLookups, radius === 0 ? 1 : 0);
  assert.equal(normal.stats.bypassedPivots, radius === 0 ? terms.length : 0);
  assert.equal(normal.trace, undefined);
  for (const result of expected.length > 1 ? normal.matches : []) {
    assert.equal(result.rank, 1);
    assert.equal(result.tieSize, expected.length);
    assert.deepEqual(result.edits, [{ op: 'replace', at: 0, from: word, to: result.term }]);
  }
  return { name, word, radius, untraced: normal.stats, traced: traced.stats };
});
console.log(JSON.stringify({ runtime: process.version, icu: process.versions.icu,
  fixture: 'U+4E00 to U+4FFF, one Han scalar per term, frequency one', cases: report }, null, 2));
