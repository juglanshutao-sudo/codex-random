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

## V2 · 2026-12-02 · Large integer publication after independent V1 review

**Review and reproduction.** The independent systems reviewer tested commit `ca67202d3a4b75835313b4537befd5a10e37610c` and found the 4,801-digit product of two legal 2,401-digit source counts failed export. The author reproduced both cases on CPython 3.12.14. JSON exited 2 with no stdout and the text path exited 2 after its heading.

**Correction.** Decimal formatting of a computed integer uses the standard library's exact Decimal conversion when the interpreter declines the ordinary conversion. The result serializer retains unquoted JSON number tokens and uses compact JSON for exceptional large-integer reports. Input parsing and the interpreter-wide digit ceiling keep their configured behavior.

**Author verification.** A subprocess regression generated the product 10^4800 and checked all 4,801 decimal digits in text, JSON groups, the logical plan and the tuple explanation. A separate run with `-X int_max_str_digits=640` exported an 801-digit result while rejecting a 641-digit workbook integer. The original failing test exited 2 before the fix. Both regressions now pass. An external consumer still needs a JSON number reader capable of handling its chosen count range. [Tests and exact inputs](test_ledger.py) · [Final run](evidence/final-tests.txt)

## V3 · 2026-12-02 · Explain two competing query results

**Gap.** In V1 the user had to run both crate queries, align their schemas, manually compare tuples and decide which row to trace. Equal totals can also conceal opposite errors in different groups.

**Change.** The CLI now compares any two named queries over one workbook. It checks schemas before evaluation, calculates extra and missing copies separately, orders differing tuples and traces the multiplicity on each side. Users can cap displayed differences and select a witness. A script can distinguish agreement, disagreement and invalid input by exit status.

**Author verification.** On the crate workbook, `python3 bagledger.py examples/pickups.json -q premature_projection --against correct_by_depot` exited 1 and identified Alder with signed delta −1. A fixture with equal total cardinality still detected four differing groups and two copies in each direction. Tests also covered equal empty bags, incompatible empty schemas, selected absent tuples and display truncation. Sixty-four seeded SQL GROUP BY aggregations independently reproduced the differential summaries, including counts omitted by the display bound. All 14 tests passed. Re-running `compare.py --seeds 256` produced byte-identical V1 evidence. [Comparison transcript](evidence/query-comparison.txt) · [Test run](evidence/final-tests.txt)

**Scope.** A counterexample disproves the rewrite on this workbook. An equality verdict concerns this dataset. Distinct output groups still reside in memory. No user study of diagnostic clarity has been performed.
