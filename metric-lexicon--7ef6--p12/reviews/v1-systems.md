# P12 · Metric Lexicon independent review

Reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P12`, V1, frozen revision `049e542f55b881af4c82c8a9e4d5e806e8b31b24`. I tested the frozen product with Node v24.22.3, ICU 78.3 and Unicode 17.0. The independent probes are reproducible from this review directory with `python3 -B review_probe.py 12`.

## Observed evidence

- `bash verify.sh` exited 0 with seven contract tests, 2,960 full and 5,920 limited oracle searches, 179,536 witness replays and 968 tie expansions. The two seeded dictionaries visited 35,660 of 101,304 possible pivots at radius 1 and visited all 101,304 at radius 7.
- An independently invoked studio query for `slp` at radius 1, limit 1 returned both rank-1 results `slip` and `slop`, with tie size 2. It visited 6 of 18 pivots.
- A fresh TSV had BOM, mixed CR and CRLF delimiters, decomposed `café` with count 7, composed `café` with count 2, and two equally frequent scientist ZWJ emoji with different skin tones. The accent spellings aggregated to frequency 9 with both aliases. Querying a third scientist emoji returned a one-grapheme replacement for each tied result. A snapshot rebuilt through stdin gave byte-identical JSON and pruning trace to the direct TSV query.
- An invalid unpaired surrogate on the second batch line exited 2 with zero stdout. Frequencies of 9,007,199,254,740,991 and 1 on the same term were rejected. A second build to an existing snapshot path failed and preserved the original hash.

## Findings

**Exact pruning can degenerate at tiny radius.** Write a TSV of the 512 distinct one-code-point Han terms starting at U+4E00, each with frequency 1. Query the dictionary for `☂` at radius 0. The CLI reports 512 visited pivots, no pruned pivots and zero matches. Every dictionary pair and every query-to-term pair is distance 1, so the equal-edge chain is expected and changing insertion order cannot help this fixture. This puts a concrete scale on the documented performance limit for compact specialist terms. A corpus-shape warning or direct lookup for exact searches would make that limit easier to manage. The contract tests and this fixture gave correct neighborhoods.

A JSONL line `{"word":"café","radius":0,"radius":1}` succeeds with radius 1, even though unknown keys produce a diagnostic. Detecting duplicate keys would help users catch a conflicting setting before the tool silently widens a search.

## Value against precedent

pybktree already exposes metric-radius traversal and SymSpell already accepts specialized frequency dictionaries and orders matches by distance and frequency. This product makes tied groups indivisible under a user limit and shows a replayable minimal witness over the same extended grapheme units it actually searches. Search traces and stable NFC alias accounting make that behavior inspectable. The fresh emoji and canonical-spelling example verifies that this extends beyond ASCII. The snapshot preserves semantics but rebuilds the tree, so the useful throughput path is batching through one reconstructed instance.

Verdict. The explainable ranked search worked across the tested normal, error and round-trip paths. The product's selectivity depends on the metric distribution and query radius.
