import assert from 'node:assert/strict';
import { Lexicon } from '../metric-lexicon.mjs';

const segmenter = new Intl.Segmenter('en', { granularity: 'grapheme' });
const chars = word => [...segmenter.segment(word.normalize('NFC'))].map(x => x.segment);
const utf8Order = (a, b) => Buffer.compare(Buffer.from(a, 'utf8'), Buffer.from(b, 'utf8'));
const add = (a, b) => a + b;

// Independent exhaustive baseline. Materialize the complete prefix-distance matrix
// and score every unique spelling without consulting pivot distances or tree links.
function matrixDistance(a, b) {
  const grid = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  grid[0] = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 0; i < a.length; i++) {
    for (let j = 0; j < b.length; j++) {
      const diagonal = grid[i][j] + (a[i] === b[j] ? 0 : 1);
      grid[i + 1][j + 1] = Math.min(diagonal, 1 + grid[i][j + 1], 1 + grid[i + 1][j]);
    }
  }
  return grid[a.length][b.length];
}

function baselineEntries(rows) {
  const buckets = Object.create(null);
  for (const [original, count] of rows) {
    const canonical = original.normalize('NFC');
    buckets[canonical] ??= Object.create(null);
    buckets[canonical][original] = (buckets[canonical][original] ?? 0) + count;
  }
  return Object.entries(buckets).map(([term, spellings]) => ({
    term,
    units: chars(term),
    frequency: Object.values(spellings).reduce(add, 0),
    aliases: Object.keys(spellings).sort(utf8Order).map(spelling => ({ spelling, frequency: spellings[spelling] })),
  }));
}

function rankings(entries, units, radius) {
  const groups = new Map();
  for (const { units: termUnits, ...entry } of entries) {
    const distance = matrixDistance(units, termUnits);
    if (distance > radius) continue;
    const key = `${distance}/${entry.frequency}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push({ ...entry, distance });
  }
  const ordered = [...groups.values()].sort(([a], [b]) => a.distance - b.distance || b.frequency - a.frequency);
  const result = [];
  for (const group of ordered) {
    const rank = result.length + 1;
    group.sort((a, b) => utf8Order(a.term, b.term));
    for (const entry of group) result.push({ ...entry, rank, tieSize: group.length });
  }
  return result;
}

function replay(units, hit) {
  const edited = [...units];
  assert.equal(hit.edits.length, hit.distance);
  for (const { op, at, from, to } of hit.edits) {
    assert.ok(Number.isInteger(at) && at >= 0 && at <= edited.length);
    switch (op) {
      case 'replace':
        assert.notEqual(from, to);
        assert.equal(edited[at], from);
        edited[at] = to;
        break;
      case 'delete':
        assert.equal(edited[at], from);
        edited.splice(at, 1);
        break;
      case 'insert':
        edited.splice(at, 0, to);
        break;
      default:
        assert.fail(`unexpected operation ${op}`);
    }
  }
  assert.deepEqual(edited, chars(hit.term));
}

function generator(seed) {
  let state = seed;
  return max => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * max);
  };
}

function shuffle(values, seed) {
  const pick = generator(seed);
  const result = [...values];
  for (let i = result.length - 1; i > 0; i--) {
    const j = pick(i + 1);
    [result[i], result[j]] = [result[j], result[i]];
  }
  return result;
}

function strings(alphabet, length) {
  if (length === 0) return [''];
  return strings(alphabet, length - 1).flatMap(prefix => alphabet.map(unit => prefix + unit));
}

function checkFixture(name, rows, words, radii) {
  const entries = baselineEntries(rows);
  const orders = [rows, [...rows].reverse(), shuffle(rows, 211), shuffle(rows, 943)];
  const tables = orders.map(order => Lexicon.fromTsv(order.map(row => row.join('\t')).join('\n')));
  // The final order round-trips through the actual snapshot schema.
  tables[3] = Lexicon.fromSnapshot(JSON.parse(JSON.stringify(tables[3].snapshot())));
  const cells = radii.map(radius => ({ radius, searches: 0, visited: 0, scan: 0,
    pruned: 0, bypassed: 0, directLookups: 0, tracedSearches: 0, tracedVisits: 0,
    minVisits: entries.length, maxVisits: 0, distinctVisitCountsAcrossOrders: 0 }));
  let witnessed = 0;
  let expanded = 0;
  for (const word of words) {
    const units = chars(word);
    for (const cell of cells) {
      const expected = rankings(entries, units, cell.radius);
      const visits = [];
      let scripts;
      for (const model of tables) {
        const result = model.query(word, { radius: cell.radius });
        assert.equal(result.query.graphemes, units.length);
        assert.equal(result.stats.uniqueTerms, entries.length);
        assert.equal(result.stats.totalMatches, expected.length);
        assert.equal(result.stats.displayedMatches, expected.length);
        assert.equal(result.stats.visitedPivots + result.stats.prunedPivots + result.stats.bypassedPivots, entries.length);
        assert.equal(result.stats.directLookups, Number(cell.radius === 0));
        assert.deepEqual(result.matches.map(({ edits, ...match }) => match), expected,
          `${name}: ${JSON.stringify(word)}, r=${cell.radius}`);
        const allScripts = result.matches.map(hit => hit.edits);
        if (scripts === undefined) scripts = allScripts;
        assert.deepEqual(allScripts, scripts);
        result.matches.forEach(hit => replay(units, hit));
        witnessed += result.matches.length;
        if (cell.radius === 0) {
          const traced = model.query(word, { radius: 0, trace: true });
          assert.deepEqual(traced.matches, result.matches);
          assert.equal(traced.trace.length, traced.stats.visitedPivots);
          assert.equal(traced.stats.bypassedPivots, 0);
          assert.equal(traced.stats.visitedPivots + traced.stats.prunedPivots, entries.length);
          cell.tracedSearches++;
          cell.tracedVisits += traced.stats.visitedPivots;
        }
        for (const limit of [1, 3]) {
          const limited = model.query(word, { radius: cell.radius, limit });
          const displayed = expected.filter(hit => hit.rank <= limit);
          assert.deepEqual(limited.matches, result.matches.slice(0, displayed.length));
          assert.equal(limited.stats.totalMatches, expected.length);
          assert.equal(limited.stats.visitedPivots, result.stats.visitedPivots);
          if (displayed.length > limit) expanded++;
        }
        const count = result.stats.visitedPivots;
        visits.push(count);
        cell.searches++;
        cell.visited += count;
        cell.scan += entries.length;
        cell.pruned += result.stats.prunedPivots;
        cell.bypassed += result.stats.bypassedPivots;
        cell.directLookups += result.stats.directLookups;
      }
      cell.minVisits = Math.min(cell.minVisits, ...visits);
      cell.maxVisits = Math.max(cell.maxVisits, ...visits);
      if (new Set(visits).size > 1) cell.distinctVisitCountsAcrossOrders++;
    }
  }
  return { name, inputRows: rows.length, uniqueTerms: entries.length, queries: words.length,
    orderings: orders.length, witnessReplays: witnessed, limitTieExpansions: expanded, cells };
}

const short = [1, 2, 3].flatMap(length => strings(['a', 'b', 'c'], length));
const tests = [checkFixture('exhaustive short strings', short.map((word, n) => [word, n % 4]),
  ['', ...short], [0, 1, 2, 3, 4])];

for (const seed of [5183, 9179]) {
  const pick = generator(seed);
  const alphabet = ['a', 'b', 'c', 'd', 'é', 'e\u0301', '🧑‍🔬', '👩‍🌾', '🇨🇳', '🇯🇵', 'Å', 'A\u030a', '考', '𐀀', '\ue000'];
  const randomTerm = () => Array.from({ length: 1 + pick(7) }, () => alphabet[pick(alphabet.length)]).join('');
  const rows = Array.from({ length: 250 }, () => [randomTerm(), pick(7)]);
  const prefixes = ['café', 'cafe\u0301', '👩‍🔬🇨🇳', '👩‍🔬🇯🇵', '🇨🇳🇯🇵', '𐀀', '\ue000', '가', '가', '✈️', '✈', 'ABC', 'abc'];
  rows.push(...prefixes.map(term => [term, 4]), ['café', 0]);
  const words = ['', ...prefixes, ...Array.from({ length: 30 }, randomTerm), ...rows.slice(0, 10).map(row => row[0])];
  tests.push(checkFixture(`seed ${seed}`, rows, words, [0, 1, 2, 4, 7]));
}

const cells = tests.flatMap(test => test.cells);
console.log(JSON.stringify({
  runtime: process.version,
  icu: process.versions.icu,
  unicode: process.versions.unicode,
  totalFullSearches: cells.map(cell => cell.searches).reduce(add, 0),
  totalLimitedSearches: 2 * cells.map(cell => cell.searches).reduce(add, 0),
  totalTracedExactSearches: cells.map(cell => cell.tracedSearches).reduce(add, 0),
  totalTracedExactVisits: cells.map(cell => cell.tracedVisits).reduce(add, 0),
  totalWitnessReplays: tests.map(test => test.witnessReplays).reduce(add, 0),
  totalTieExpansions: tests.map(test => test.limitTieExpansions).reduce(add, 0),
  fixtures: tests,
}, null, 2));
