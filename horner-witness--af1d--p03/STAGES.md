# Development evidence

## V0 · Scope, locked comparison and arithmetic checks

Consulted the four sources in PROTOCOL.md before implementation and fixed the accuracy and reference-discrepancy thresholds. The registered method is independent of observations. The original proposal name was changed to Horner Witness to resolve a registry collision. Built a small operation-level test matrix covering both signs, exact powers of two, unequal scales, and a neighboring float above one. Compared sums of each rounded value and its residual with exact rational arithmetic. Checked coefficient expansion against the independent factored expression and an example trace. The first pre-implementation test invocation failed at module import as recorded in evidence/v0-red.txt.

## V1 · Complete sweep, references and replay

Added the full 480-case grid, three control families, exact condition bands, a 160-digit comparator, deterministic CSV/JSON/Markdown export, per-operation JSON traces, an optional figure and a Chinese walkthrough. Observed empirical failure of the proposed zero-discrepancy requirement. The initial test had mistakenly asserted that high precision must always match; replaced that assertion with an independent check of the actual discrepancy flag and exact neighbor-midpoint identity for observed mismatches. Kept the original protocol, inputs, comparator precision and negative decision.

Tested with CPython 3.12.14 on Linux and Matplotlib 3.10.8 for the optional figure. Six test methods exercise the arithmetic, coefficient identities, trace, threshold boundaries, population and reproducible exports. The full command sequence and exported evidence are in README.md. Skills used for the work included grill-me, brainstorming, writing-plans, test-driven-development, systematic-debugging and verification-before-completion. Sources were read via web search. The CLI uses only Python's standard library.

V2 and V3 are reserved for independent review, targeted changes and release reproduction.

V2 reproduced the reviewer's false positive after removing nine baseline failures and added a unique full-grid identity check. V3 reran the same inputs at seven decimal precisions, outside the registered decision; the report includes every failed identity. Seven regression tests pass and the 1,444 raw observations match the V1 export byte for byte.
