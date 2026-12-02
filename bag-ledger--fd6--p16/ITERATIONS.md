# Development record

## V0 · 2026-12-02 · Core probe

**Question.** Can grouped counts reproduce a duplicate join followed by a colliding projection, and can an empty input still expose a bad column?

**Implementation.** A standalone Python probe used a counted method on the left-hand groups and a real SQLite query over expanded rows. Two red rows × three bindings plus one blue row × three bindings should project to one group with nine copies. A separate empty-table query should fail column resolution.

**Observed.** Both methods gave nine. SQLite rejected the missing column on an empty table. Reproduce with `python3 probe.py`. The probe motivated a schema phase independent of row iteration. It covers one join key and one projection only. [Probe output](evidence/v0.txt)

## V1 · 2026-12-02 · Full workflow, author verification

**Implementation.** Added a strict nested grammar, typed schema pass, compact bag representation, eight operators including three ALL set operations, composite equijoins, compressed input, readable plans, optional groups, bounded tuple explanations and structured JSON output. Two synthetic workbooks demonstrate different causes of count surprises.

**Verification.** CPython 3.12.14 and SQLite 3.53.1 on x86_64. Ran the commands in the README, the two crate queries, a JSON export and help. The North explanation computes 2 × 3 + 1 × 3 = 9. The crate example shows that early projection masks one missing produce crate at Alder. Checked CLI subprocess JSON, per-node cardinality, schema checking of empty inputs, absent tuples, zero-column bags, compressed large counts and diagnostic paths. Nine tests passed, including forty differential seeds. [Test run](evidence/tests.txt) · [Sample JSON export](evidence/shared.json)

**Cross-check.** Across 256 seeds all 2,048 SQLite node comparisons and 3,072 expanded-list node comparisons agreed, including group counts and totals. 76 SQL roots were empty and 132 plans used two join keys. These measurements concern the authored corpus and integer/text common subset. The list oracle is structurally distinct from the counted arithmetic used in the engine. [Raw per-seed results](evidence/differential.tsv)

**Remaining.** Independent review and feedback are pending at this freeze. The tuple witness retraces a complete projection input when answering a single-row question; the materialized tree limits large distinct data. A useful subsequent comparison would measure the cost of bounded witnesses and the impact of any optimization. Clarity of diagnostic text has only author-level and automated checks.
