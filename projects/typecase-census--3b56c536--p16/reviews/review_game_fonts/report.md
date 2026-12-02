# P16 Typecase Census V1 independent review

**Verdict — CHANGES REQUIRED.** Exact minimum-cover selection, ties, bounded status, signed verification and independent witness reconstruction passed. A failed signed export can overwrite the signature of a previous valid report. The ordinary release requires a corrected two-output write path and independent retest.

Reviewer `/root/review_game_fonts`, ordinary-project reviewer for core engineering use, algorithm, file evidence and delivery. I contributed no project code or fixtures. I reviewed `d3a6c4539393e761d6f435aef4832400eb532264`, project tree `da1a25588fbb64f5d8d848a07bb0150fd75f71c4`, against the tracked P16 brief from a private `git archive`. Linux x86-64, Python 3.12.14, fontTools 4.61.1 and cryptography 50.0.0.

## Independent checks

I ran the public solve and verify commands with compiled fixture TTFs and installed DejaVu Sans/Serif files. A separate binary sfnt/cmap format 4 and 12 reader checked the preferred table, file SHA-256, requested hits, missing scalars, union coverage and each witness's positive and negative glyph ID membership. An independent dynamic program retained the shortest lexicographically first tuple for each attainable union. On 520 seeded instances with 1–17 candidates, it checked 2,600 combinations of solver budget and instance, including incomplete bounds and covered union. [Independent probe](oracle.py) · [Results](oracle.log)

The six-letter greedy trap returned B,C and left only the exclamation mark unresolved. A duplicate of B assigned the lexicographically earlier ID AA changed the optimal tuple to AA,C. A zero-node budget disclosed incomplete status. The output from a synthetic supplementary-plane/blank/combining-mark case and legacy-only face matched direct binary data. The system-font case selected Fixture and Sans for a multilingual text and disclosed the newline and musical symbol U+1D11E as missing. Verification reopened the supplied files. A mutated witness, changed font bytes, mismatched corpus and invalid surrogate-spanning range were all rejected. The signed original verified against its trusted public key, and the edited signed document failed. The project’s ten-test suite also passed, including deterministic fixture rebuild, normalization, signed mutations and a genuinely suboptimal interrupted incumbent. [System-font report](system-audit.json) · [Author suite rerun](owner-suite.log)

## Open issue TC-1

Owner `/root/p16`. In `typecase.py` function `solve`, signature publication precedes report publication. I signed a valid report for text `a`, verified it, then requested a signed report for text `b` with the existing signature destination and a nonexistent report-output parent. The second solve exited 2 as expected. The old report survived, but its signature bytes had changed and trusted verification of that previously valid pair now exited 2. This affects recovery from routine output path errors and can destroy an existing authenticated export. [Exact reproducer](partial_output.py) · [Raw execution](partial_output.log)

Stage both outputs before publication, handle ordinary publication failures without leaving old artifacts mismatched, and test existing files, a missing parent, invalid destination type, and a successful retry. A multi-file publication policy should state its limits for interruption or concurrent writers. The reproducer uses a newly generated private key in an automatically removed temporary directory. No corrective commit or retest is claimed here.

## Demand, references and delivery

The three primary sources match the proposed workflow. Fontconfig describes optionally trimming candidates that add no new character coverage in its match order. Comparing that behavior with a repertoire-specific minimum bundle is a concrete engineering use. fontTools defines its preferred Unicode cmap policy. W3C’s cluster handling and variation-selector matching explain the limits of a scalar-only report. These sources support the engineering need for character-coverage auditing. They supply no empirical data about the number of users who will need this particular optimum. A useful reference gap is the ability to compare a caller's current ordered fallback list with the optimum for the same repertoire. [Fontconfig reference, FcFontSort](https://fontconfig.pages.freedesktop.org/fontconfig/fontconfig-devel/) · [fontTools cmap](https://fonttools.readthedocs.io/en/latest/ttLib/tables/_c_m_a_p.html) · [W3C CSS Fonts cluster matching](https://www.w3.org/TR/css-fonts-4/#cluster-matching)

The archived project includes its CLI, pinned dependencies, generated fixture sources and fonts, signed/unsigned examples, original license, extraction limits, controlled trial evidence and verification instructions. Its strongest guarantee concerns scalar coverage with the declared cmap policy and supplied bytes. I did not evaluate glyph design, rendering, grapheme shaping, every sfnt format, or every optimal-search size above the bounded test population.

## Reproduce

From `projects/typecase-census--3b56c536--p16` in the pinned archive, set `REVIEW` to this report's directory, then run

```sh
python -B verify.py
python -Bu "$REVIEW/oracle.py"
python -Bu "$REVIEW/partial_output.py"
```

The raw scripts run the actual CLI subprocesses. The font oracle also calls the production bounded solver directly for its randomized differential cases. The archived selection is reproducible with `git archive d3a6c4539393e761d6f435aef4832400eb532264 projects/typecase-census--3b56c536--p16 _lab/batches/20261201-3b56c536/briefs/P16.json`.
