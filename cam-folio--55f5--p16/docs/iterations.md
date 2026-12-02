# Iteration evidence

## V0 · Distinguish a normal offset from radial subtraction

Goal. Falsify the envelope construction and the sign convention before producing a profile. Implemented the analytic Cartesian left-normal offset and the local derivative factor. A separate periodic polar fixture differentiates pitch coordinates by centred differences. A synthetic jet sets curvature to precisely the reciprocal of the roller radius.

Check with `python3 -B tests/v0_probe.py`. Across 361 points, maximum normal-to-tangent residual was 9.93e-11 mm and maximum distance error 9.77e-15 mm. The deliberately radial comparator reached 0.69766 mm of tangential error. The cusp fixture returned exactly zero offset factor. The protocol for the later peak-angle experiment was frozen before running it. Neither fixture evaluates global interference. [Raw](../evidence/v0.json)

## V1 · Work from a motion table to a closed outline and reusable audit

Implemented four analytic stroke laws and dwell, finite one-sided derivatives, two original full-cycle designs, local geometry and threshold flags, physical-scale SVG, reusable CSV and JSON. Added the registered 36-cell experiment and its reference search, complete measurements and plot.

Run both README design commands and `python3 -B -m unittest discover -s tests -v`. The default transfer design yielded 0 flagged pressure or offset rows. At 0.5° the intentionally short rise yielded 105 over-limit rows, 10 local-offset risk rows and a minimum factor of −2.24558 on the left of the 25° join. Ten tests passed, including XML/CSV independent re-import. The 144 study estimates supported each frozen hypothesis in its specified domain. Ten of the 24 higher-lift cases remained below the H1 per-case threshold. [Test log](../evidence/v1-tests.txt) · [Nominal report](../evidence/index-wheel-report.json) · [Risk report](../evidence/short-stroke-report.json)

Open limits at this stage include sampling between grid points, global geometric collisions, other follower arrangements, dynamics and out-of-sample generalization. A separate reviewer can reproduce and challenge these results.

## V2 · Re-run the registered cycles and resolve a dwell threshold false positive

Three independent V1 reviewers reproduced H1–H3 and identified that the research executable had run only the rising segments of the registered four-part schedules. The replication reviewer also found a numerical false positive for an allowed pure dwell at Rb = 1.00000001e-6 mm, Rr = 1e6 mm. At 30° increments V1 reported 13 flagged rows because subtracting nearly equal terms rounded the factor below the 1e-12 cutoff.

The experiment now constructs 36 full validated schedules and executes the public sampler on each. Each cycle's row counts, peak comparisons, mirror, dwell and closure residuals ship in full_cycles.csv. The original measurements and decisions reproduced byte-for-byte. Of 22,272 kinematic rows there were 4,644 rise/return pairs and 12,984 dwell rows. Maximum mirrored pressure residual was 3.55e-14°, and all full-cycle peaks matched the original 128-grid measurements. Dwell geometry now computes the exact circle ratio Rb/(Rb+Rr) from the separately retained base-plus-lift. The general normal offset uses radial and transverse components and a rationalized speed difference to avoid cancellation near dwell.

Reproduce with the README experiment command, 12 unit tests, and the near-threshold fixture in test_dwell_threshold. At the reviewer's exact geometry the CLI returned 0, factor 1.000000009999e-12 and zero flagged rows at 30°. The adjacent accepted base of 1e-6 mm remains flagged under the documented margin. This is an author verification, recorded separately from independent retests. Sampling still limits continuous extrema and global-contact conclusions. [Full cycles](../evidence/study/full_cycles.csv) · [Recovery summary](../evidence/v2-checks.json)

## V3 · Find and act on pressure peaks between grid rows

The independent replication reviewer supplied a harmonic counterexample where the existing maximum angular step misses the pressure preference. The literature reviewer independently solved the METU stationary equation and the corresponding base-radius constraint. Integrated both analyses into every CLI report. Four supported positive-rate laws have strictly concave log rate, yielding one bracketed half-stroke stationary point and one pressure-only sizing witness per moving segment. The sampled extrema remain available as the CSV audit and for comparison.

The 75° harmonic witness at lift/prime ratio 2.3 records zero pressure or offset flags at a 30° maximum step. The refined criterion locates 56.64769278° at 24.02665583°, above 56.4°, and the public command now returns 3. The corresponding base-radius lower bound is 39.78037633 mm. The published cycloidal example yields 26.10928650° at 53.81454473° and a lower bound of 50.36788546 mm. Independent golden-search results in all 36 archived cases agree with the segment solver within 1e-11°. Five harmonic holdouts agree with the closed form to 1e-12°. Tests cross the predicted radius bound by ±0.0001 mm in three complete designs and compare rotating-frame signs for nonzero starting lifts.

Run the two commands in peak-equation.md and the README test command. Eighteen checks passed, and all three study data files regenerated byte-for-byte. The bounds apply to ideal centred translation with the supplied four stroke laws. Offset extrema are still sampled; the pressure-only bound does not assess interference or dynamic contact. [Equations and commands](peak-equation.md) · [Coarse-angle witness](../evidence/between-rows-report.json) · [METU report](../evidence/metu-pressure-report.json) · [Test log](../evidence/v3-tests.txt)
