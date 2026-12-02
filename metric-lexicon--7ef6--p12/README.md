# 近词检索树 · Metric Lexicon

Load a specialist word-frequency lexicon, choose an edit radius, and inspect every spelling within that radius. Each hit includes the normalized term, original spellings and counts, and a minimal sequence of edits. The tool runs offline and searches whole terms. It is intended for editors and developers who want to inspect a custom dictionary and explain why a suggestion appeared.

## Start here

Use Node.js 22 or newer with `Intl.Segmenter`. The recorded run used Node v24.22.3, ICU 78.3, and Unicode 17.0. There is no package installation. The demo and verification scripts use Bash and standard filesystem utilities.

```sh
node lexicon.mjs --help
bash examples/demo.sh
bash verify.sh
```

The demo queries the included workshop vocabulary for `slp` at radius 1. `slip` and `slop` both have frequency 8 and distance 1, so both appear even with `--limit 1`. Search visits 6 of the 18 unique terms. The demo also builds a snapshot, checks that its results are byte-identical to a direct query, and runs three multilingual requests as a batch.

## Bring your own dictionary

Save one `term<TAB>frequency` pair per line as UTF-8. Use a literal tab, no header, and nonnegative decimal integers with no leading zeroes except `0`. Terms may contain spaces. Exact spelling, whitespace and case are kept. Empty lines are ignored, with LF, CRLF, or CR line endings and an optional UTF-8 BOM. Terms must be nonempty and ASCII controls are rejected. Counts and combined counts must fit in JavaScript's exact integer range up to `9007199254740991`.

```sh
node lexicon.mjs query --lexicon examples/studio.tsv --word slp --radius 1 --limit 1 --trace
node lexicon.mjs build --lexicon examples/studio.tsv --output studio.index.json
node lexicon.mjs query --index studio.index.json --word '青磁' --radius 1
node lexicon.mjs batch --index studio.index.json --queries examples/queries.jsonl
```

`query` emits one JSON document. `batch` reads one JSON object per line with required `word` and `radius`, plus optional `limit` and `trace`, and emits one JSON result per request. Each request field may appear only once, including keys written with equivalent JSON escapes. Use `--queries -` to pipe requests from stdin or `--lexicon -` to pipe the TSV. Either `query` or `batch` can read an index from stdin with `--index -`. Only one input can use stdin for a batch. `--word=` searches for the empty string and `--word=-term` passes an initial dash. Radius must be nonnegative and limit must be positive. Input errors return exit status 2 and a diagnostic on stderr. A bad request anywhere in a batch produces no results.

`build` creates a new file atomically on a filesystem supporting hard links, and refuses to replace an existing file. The snapshot stores validated NFC entries and original aliases in tree insertion order along with the Unicode policy. Loading it checks the format, policy, aliases and counts. The first query that needs a tree reconstructs it from those entries and later queries reuse it. Exact-only batches can use the entry map for every request. If ICU, Unicode, or the resolved segmentation locale differs, build a new snapshot from the original TSV under the new runtime.

## Read a result

- `query` gives the original term, NFC term, grapheme count, radius, and optional display limit. `runtime` and `policy` record the Node and segmentation versions.
- `matches` are ordered by increasing distance, decreasing total frequency, and Unicode scalar order. Every group equal in both distance and frequency shares its 1-based `rank` and `tieSize`. A group beginning at or before the display limit is returned whole. `stats.totalMatches` counts every qualifying term before the display limit.
- `aliases` retain original spellings and per-spelling counts. In the sample, `café glaze` and `café glaze` map to one NFC term with total frequency 5. `Café glaze` remains a separate term.
- `edits` transform the NFC query's grapheme sequence into the matched term. Apply them in order. `at` is a zero-based index in the current token sequence, so deletion shifts the later positions. `from` names a removed or replaced grapheme and `to` names an inserted or replacement grapheme. Apply the edits to the token sequence before joining it back into a string.
- `stats.strategy` identifies `exact-lookup` or `bk-tree`. A radius-zero query without `--trace` records one lookup, zero visited or pruned pivots, and the number of pivots bypassed. A tree query counts visited pivots, pruned pivots, and pruned branch roots. With `--trace`, each pivot records its exact distance and whether each child edge was traversed. One pruned branch root can account for multiple pruned pivots.

## Search mechanism

The metric counts insertion, deletion and replacement of an extended grapheme cluster at cost 1 each. Concatenating the clusters recovers the NFC term, so distance zero is equivalent to NFC equality. Untraced exact searches look up that spelling directly and can skip tree construction altogether.

When a positive radius or trace is requested, terms are segmented with `Intl.Segmenter('en', { granularity: 'grapheme' })` and inserted into the BK-tree. The first distinct term is the root. During insertion, a term follows the child edge equal to its full distance from the current pivot, or creates that edge if absent. Every descendant in an edge's subtree therefore has that edge distance from the pivot.

If a query has exact distance `d` from a pivot, a child edge `e` can contain a radius-`r` match only when `|e - d| ≤ r`, by the triangle inequality. Both endpoints are included. The engine computes `d` in full with two dynamic-programming rows because a cutoff sentinel gives the wrong band. Matching nodes are ranked after traversal. For each displayed hit, a suffix-distance matrix reconstructs an optimal script, preferring equal graphemes, then replacement, deletion and insertion among optimal moves.

## Workflow evidence and references

Sources inspected 2026-12-02. The project includes an original, manually authored ceramics example with illustrative counts and deterministic generated test data. No comparator code, word-frequency corpus, or Unicode tables are bundled.

- **pybktree 1.1**, released 2017-08-22, MIT. The documented generic metric tree exposes distances and neighbors within a radius. This CLI adds a Unicode word-frequency format, canonical spellings and aliases, tie-aware ordering, and edit witnesses to that workflow. [Repository](https://github.com/benhoyt/pybktree) · [Release](https://pypi.org/project/pybktree/1.1/)
- **SymSpell 6.7.3**, released 2025-01-04, MIT. Its docs show that users can supply a custom domain word-frequency dictionary and request all suggestions ordered by distance then frequency. I infer that editors of specialty lexicons can benefit from seeing tied candidates and the edits that explain their ranking. Metric Lexicon uses a BK-tree, preserves case, and exposes its grapheme witnesses and pruning trace. [Dictionary format](https://github.com/wolfgarbe/SymSpell#dictionary-file-format) · [Release and lookup modes](https://www.nuget.org/packages/SymSpell/6.7.3)
- **Unicode Standard Annex #29**, revision 47 dated 2025-08-17 for Unicode 17.0. It defines grapheme boundaries including multi-code-point text elements. The project uses the runtime segmenter and adds the NFC, case, edit, and ranking policy around those boundaries. [Annex](https://www.unicode.org/reports/tr29/tr29-47.html) · [Unicode data and software license](https://www.unicode.org/license.txt)

## Evidence and limits

- **V0.** A two-case probe derived expected neighborhoods by exhaustive matrix distance. At radius zero, a cutoff sentinel missed the exact match. An exclusive interval missed both boundary hits. The exact rule recovered all expected terms and pruned a disjoint edge. [Plan](evidence/v0-plan.md) · [Raw result](evidence/v0-raw.json)
- **V1.** Seven contract and subprocess checks cover input validation, CLI and snapshot round trips, NFC aliases, scalar ranking, boundary ties, grapheme edits, and pruning. An independent full-matrix exhaustive scan matched 2,960 full and 5,920 limited searches over short strings and two seeded dictionaries in four insertion orders. It replayed 179,536 witnesses and observed 968 limit expansions. [Contract](evidence/v1-contract-raw.txt) · [Oracle](evidence/v1-oracle-raw.json) · [Demo output](evidence/v1-demo-raw.txt)
- **V2.** Duplicate request fields now produce a line-level error. The review regressions also cover key-like strings in request values, canonical aliases with mixed line endings, and a skin-tone ZWJ tie spanning the display boundary after an earlier ranked term. [Failing duplicate-field check](evidence/v2-review-red.txt) · [Passing review checks](evidence/v2-review-raw.txt)
- **V3.** The exhaustive oracle checks both exact-lookup and traced tree results on 592 radius-zero requests. In the reviewer's 512 single-Han-term fixture, exact lookup visits zero pivots for both a miss and a hit at the end of the chain. The same traced cases visit all 512 and give identical matches. At radius 1, the one-grapheme query returns an indivisible tie of 512 hits even with limit 1, while the two-grapheme query returns none. Both visit all 512 pivots. [Dense Han fixture](evidence/v3-dense-raw.json) · [Current oracle](evidence/v3-oracle-raw.json) · [Full verification](evidence/v3-verify-raw.txt)

At radius 1 the two seeded dictionaries visited 35,660 of 101,304 possible pivots across all tested queries and insertion orders. At radius 7 they visited all 101,304. Visit counts measure query-time distance comparisons. Timings also depend on dictionary parsing, any tree construction, word length, witness generation, and output size. Insertion order can materially change search effort, and a tree can degenerate into a chain when every distinct pair has the same distance. The engine holds the complete dictionary and batch input and output in memory. Witness generation uses a matrix proportional to the product of the two grapheme lengths for each displayed non-exact hit. A display limit saves witness and output work while a tree search still visits the full admissible region.
