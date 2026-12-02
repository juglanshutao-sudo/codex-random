const segmenter = new Intl.Segmenter('en', { granularity: 'grapheme' });
const policy = Object.freeze({
  normalization: 'NFC',
  case: 'preserve',
  metric: 'unit-grapheme-levenshtein',
  segmentation: 'Intl.Segmenter',
  locale: segmenter.resolvedOptions().locale,
  icu: process.versions.icu,
  unicode: process.versions.unicode,
});
const snapshotFormat = 'metric-lexicon/1';
const unsignedDecimal = /^(?:0|[1-9][0-9]*)$/u;
const control = /[\u0000-\u001f\u007f]/u;

function compareScalars(a, b) {
  let offset = 0;
  while (offset < a.length && offset < b.length) {
    const left = a.codePointAt(offset);
    const right = b.codePointAt(offset);
    if (left !== right) return left - right;
    offset += left > 0xffff ? 2 : 1;
  }
  return a.length - b.length;
}

function graphemes(normalized) {
  return Array.from(segmenter.segment(normalized), item => item.segment);
}

function validateText(value, label, allowEmpty = false) {
  if (typeof value !== 'string' || !value.isWellFormed() || control.test(value)
      || (!allowEmpty && value.length === 0)) {
    throw new Error(`${label} must be ${allowEmpty ? '' : 'nonempty '}Unicode text without ASCII controls`);
  }
}

function integer(value, label, minimum) {
  if (!Number.isSafeInteger(value) || value < minimum) {
    throw new Error(`${label} must be a safe integer ≥ ${minimum}`);
  }
  return value;
}

export function decimalInteger(value, label, minimum = 0) {
  if (typeof value !== 'string' || !unsignedDecimal.test(value)) {
    throw new Error(`${label} must be a decimal integer ≥ ${minimum}`);
  }
  return integer(Number(value), label, minimum);
}

function addCount(a, b, label) {
  return integer(a + b, label, 0);
}

function distance(a, b) {
  if (a.length < b.length) [a, b] = [b, a];
  let previous = new Uint32Array(b.length + 1);
  let current = new Uint32Array(b.length + 1);
  for (let j = 0; j <= b.length; j++) previous[j] = j;
  for (let i = 1; i <= a.length; i++) {
    current[0] = i;
    for (let j = 1; j <= b.length; j++) {
      current[j] = Math.min(previous[j] + 1, current[j - 1] + 1,
        previous[j - 1] + Number(a[i - 1] !== b[j - 1]));
    }
    [previous, current] = [current, previous];
  }
  return previous[b.length];
}

function witness(a, b) {
  const costs = Array.from({ length: a.length + 1 }, () => new Uint32Array(b.length + 1));
  for (let i = a.length; i >= 0; i--) costs[i][b.length] = a.length - i;
  for (let j = b.length; j >= 0; j--) costs[a.length][j] = b.length - j;
  for (let i = a.length - 1; i >= 0; i--) {
    for (let j = b.length - 1; j >= 0; j--) {
      costs[i][j] = Math.min(costs[i + 1][j] + 1, costs[i][j + 1] + 1,
        costs[i + 1][j + 1] + Number(a[i] !== b[j]));
    }
  }

  // j is the cursor in the edited sequence after the prefix already matches.
  const edits = [];
  for (let i = 0, j = 0; i < a.length || j < b.length;) {
    const cost = costs[i][j];
    if (i < a.length && j < b.length && a[i] === b[j]) {
      i++;
      j++;
    } else if (i < a.length && j < b.length && costs[i + 1][j + 1] + 1 === cost) {
      edits.push({ op: 'replace', at: j, from: a[i], to: b[j] });
      i++;
      j++;
    } else if (i < a.length && costs[i + 1][j] + 1 === cost) {
      edits.push({ op: 'delete', at: j, from: a[i] });
      i++;
    } else {
      edits.push({ op: 'insert', at: j, to: b[j] });
      j++;
    }
  }
  return edits;
}

function parseEntries(text) {
  if (typeof text !== 'string') throw new Error('lexicon must be a text string');
  const entries = new Map();
  const lines = text.replace(/^\ufeff/u, '').split(/\r\n|\r|\n/u);
  for (let i = 0; i < lines.length; i++) {
    if (lines[i] === '') continue;
    const label = `lexicon line ${i + 1}`;
    const columns = lines[i].split('\t');
    if (columns.length !== 2) throw new Error(`${label} must contain term TAB frequency`);
    const [spelling, rawCount] = columns;
    validateText(spelling, `${label} term`);
    const count = decimalInteger(rawCount, `${label} frequency`);
    const term = spelling.normalize('NFC');
    if (!entries.has(term)) entries.set(term, { term, frequency: 0, aliases: new Map() });
    const entry = entries.get(term);
    entry.frequency = addCount(entry.frequency, count, `${label} combined frequency`);
    entry.aliases.set(spelling, (entry.aliases.get(spelling) ?? 0) + count);
  }
  const normalizedEntries = Array.from(entries.values(), ({ term, frequency, aliases }) => ({
    term,
    frequency,
    aliases: Array.from(aliases, ([spelling, count]) => ({ spelling, frequency: count }))
      .sort((a, b) => compareScalars(a.spelling, b.spelling)),
  }));
  return indexEntries(normalizedEntries);
}

function validateSnapshot(snapshot) {
  if (snapshot?.format !== snapshotFormat || !Array.isArray(snapshot.entries)) {
    throw new Error(`index must use format ${snapshotFormat} with an entries array`);
  }
  if (Object.entries(policy).some(([key, value]) => snapshot.policy?.[key] !== value)) {
    throw new Error(`index Unicode policy differs from this runtime (ICU ${policy.icu}, Unicode ${policy.unicode}, locale ${policy.locale}); rebuild from the original TSV`);
  }
  const terms = new Set();
  const entries = snapshot.entries.map((entry, i) => {
    const label = `index entry ${i + 1}`;
    const term = entry?.term;
    validateText(term, `${label} term`);
    if (term !== term.normalize('NFC') || terms.has(term)) {
      throw new Error(`${label} term must be unique and in NFC`);
    }
    terms.add(term);
    if (!Array.isArray(entry.aliases) || entry.aliases.length === 0) {
      throw new Error(`${label} must have at least one alias`);
    }
    const spellings = new Set();
    let frequency = 0;
    const aliases = entry.aliases.map(alias => {
      const spelling = alias?.spelling;
      validateText(spelling, `${label} alias`);
      if (spelling.normalize('NFC') !== term || spellings.has(spelling)) {
        throw new Error(`${label} alias must be unique and normalize to its term`);
      }
      spellings.add(spelling);
      const count = integer(alias.frequency, `${label} alias frequency`, 0);
      frequency = addCount(frequency, count, `${label} combined frequency`);
      return { spelling, frequency: count };
    }).sort((a, b) => compareScalars(a.spelling, b.spelling));
    if (frequency !== entry.frequency) throw new Error(`${label} frequency differs from the alias sum`);
    return { term, frequency, aliases };
  });
  return indexEntries(entries);
}

function indexEntries(entries) {
  return new Map(entries.map(entry => [entry.term, entry]));
}

function buildTree(entries) {
  let root = null;
  for (const entry of entries) {
    const node = { entry, units: graphemes(entry.term), children: new Map() };
    if (root === null) {
      root = node;
      continue;
    }
    for (let pivot = root;;) {
      const edge = distance(node.units, pivot.units);
      if (!pivot.children.has(edge)) {
        pivot.children.set(edge, node);
        break;
      }
      pivot = pivot.children.get(edge);
    }
  }
  return root;
}

function copyEntry({ term, frequency, aliases }) {
  return { term, frequency, aliases: aliases.map(alias => ({ ...alias })) };
}

function compareHits(a, b) {
  return a.distance - b.distance || b.entry.frequency - a.entry.frequency
    || compareScalars(a.entry.term, b.entry.term);
}

function rankedMatches(hits, units, limit) {
  hits.sort(compareHits);
  const matches = [];
  for (let first = 0; first < hits.length && first < limit;) {
    const head = hits[first];
    let end = first + 1;
    while (end < hits.length && hits[end].distance === head.distance
        && hits[end].entry.frequency === head.entry.frequency) end++;
    for (let i = first; i < end; i++) {
      const { entry, units: termUnits, distance: editDistance } = hits[i];
      matches.push({
        ...copyEntry(entry),
        distance: editDistance,
        rank: first + 1,
        tieSize: end - first,
        edits: editDistance === 0 ? [] : witness(units, termUnits),
      });
    }
    first = end;
  }
  return matches;
}

function searchTree(root, units, radius, trace) {
  const hits = [];
  const details = [];
  let visitedPivots = 0;
  let prunedBranches = 0;
  const pending = root ? [root] : [];
  while (pending.length > 0) {
    const node = pending.pop();
    visitedPivots++;
    // A cutoff sentinel is unsafe here. The real distance determines the band.
    const exact = distance(units, node.units);
    if (exact <= radius) hits.push({ entry: node.entry, units: node.units, distance: exact });
    const branches = [];
    for (const [edge, child] of node.children) {
      const visit = Math.abs(edge - exact) <= radius;
      if (visit) pending.push(child);
      else prunedBranches++;
      if (trace) branches.push({ edge, child: child.entry.term, visit });
    }
    if (trace) details.push({ pivot: node.entry.term, distance: exact, branches });
  }
  return { hits, details, visitedPivots, prunedBranches };
}

export class Lexicon {
  #entries;
  #root;

  constructor(text) {
    this.#entries = parseEntries(text);
  }

  static fromTsv(text) {
    return new Lexicon(text);
  }

  static fromSnapshot(snapshot) {
    const model = new Lexicon('');
    model.#entries = validateSnapshot(snapshot);
    return model;
  }

  get size() {
    return this.#entries.size;
  }

  snapshot() {
    return { format: snapshotFormat, policy, entries: Array.from(this.#entries.values(), copyEntry) };
  }

  query(word, { radius, limit, trace = false } = {}) {
    validateText(word, 'query', true);
    integer(radius, 'radius', 0);
    if (limit !== undefined) integer(limit, 'limit', 1);
    if (typeof trace !== 'boolean') throw new Error('trace must be boolean');
    const normalized = word.normalize('NFC');
    const units = graphemes(normalized);
    // Clusters concatenate to the NFC spelling, so distance zero is equivalent
    // to equality of the normalized keys. An explicit trace still audits the tree.
    const directLookup = radius === 0 && !trace;
    let search;
    if (directLookup) {
      const entry = this.#entries.get(normalized);
      search = { hits: entry ? [{ entry, units, distance: 0 }] : [], visitedPivots: 0, prunedBranches: 0 };
    } else {
      if (this.#root === undefined) this.#root = buildTree(this.#entries.values());
      search = searchTree(this.#root, units, radius, trace);
    }
    const { hits, details, visitedPivots, prunedBranches } = search;
    const matches = rankedMatches(hits, units, limit ?? Infinity);
    const result = {
      query: { word, normalized, graphemes: units.length, radius, limit: limit ?? null },
      runtime: process.version,
      policy,
      stats: {
        strategy: directLookup ? 'exact-lookup' : 'bk-tree',
        uniqueTerms: this.size,
        directLookups: Number(directLookup),
        visitedPivots,
        prunedPivots: directLookup ? 0 : this.size - visitedPivots,
        bypassedPivots: directLookup ? this.size : 0,
        prunedBranches,
        totalMatches: hits.length,
        displayedMatches: matches.length,
      },
      matches,
    };
    if (trace) result.trace = details;
    return result;
  }
}
