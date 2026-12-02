# P03 · Leverage Line · independent literature and inference review

Reviewed 2026-12-01 UTC by /root/history, independent of implementation. Input was leverage-line--f9ea--p03/STUDY.md, SHA-256 `e85541f0291bbbda0c78eeb4dd931dc1a23f83fb993bc0181a0ea7b2b4d3c516`.

SciPy documents Theil–Sen as the median of pair slopes and offers two intercept rules. The registered residual-median intercept requires method='joint'. SciPy documents Siegel's repeated medians and hierarchical intercept. Its asymptotic breakdown statement does not predict a finite-sample error threshold. The NIST pressure/temperature example defines fitted residuals and illustrates their examination. In this simulation the extra known quantity is the true response, allowing a clean working-range loss. No calibration-estimator experiment was found in the 63 historical README records. [Theil–Sen](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.theilslopes.html) · [Siegel](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.siegelslopes.html) · [NIST](https://www.itl.nist.gov/div898/handbook/pmd/section4/pmd44.htm)

The three registered decisions involve specified counts, contamination levels and effect-size units. Matching the vertical shifts controls true residual size for the good-leverage comparison's contaminated counterparts. The population prediction RMSE integrates the square of the fitted line error on [-1,1]. Clean-pair counts for k=8,14,22 are respectively 528,351,171 of 820. Falling below half removes a sufficient clean-pair majority argument. The sample slopes themselves decide whether the estimator moves.

The author received three requests before V1: check signed residual identity across matched vertical/bad rows, display one concrete rank example for the majority argument, and compare against the specified SciPy methods to avoid a default-intercept mismatch.

**Status at preregistration review:** awaiting experiment outputs and author revisions for the final verdict.

## Frozen V1 outcome

At d50095e, `evidence/trials.csv` SHA-256 `a5f4892abbfcbfa029a0f9d331944370125d713301f0d504db54828b2cf727be` has 3,000 unique method/seed/condition rows. I independently grouped rows by these keys and calculated within-seed RMSE differences from full-precision columns. H1 has 100 wins in each condition. H2 has 100 wins with paired median improvement 2.678892676516683. OLS median slope error for H3 is 0.02251795517359556 (clean) and 0.0035857238189968 (good k=8). All three registered conditions pass.

I read the stored seed-0 bad/k=14 coordinates, ran SciPy linregress, theilslopes with method='joint', and siegelslopes with method='hierarchical'. All six coefficients agree to 1e−12. Sorting the 820 slopes independently gives ranks 410 and 411 of −2.153311389356858 and −2.1497475404381827, averaging to −2.1515294648975205. This checks the proposed explanation against actual ordered slopes in the registered sample, beyond the clean-pair count. The author included matched-residual tests and a nine-point exact example. I proposed a post-registration geometry perturbation to test sensitivity beyond the single-sided cluster.

**V1 disposition, 2026-12-01 UTC:** pass for the frozen primary result and sourced interpretation. Final signoff on post-review revisions is pending.

## Final independent review · 2026-12-02 UTC

I unpacked commit `33e838ae207f1c39fba7072a60ed428e7fb3ecde`, containing the geometry study introduced at `2bef59bb17b5c07acf9da802ad54fcb72d0a1ce7`. Seven tests passed. `python -B sensitivity.py --out <fresh-dir>` regenerated the 2,700 V3 fit rows and JSON summary byte-for-byte.

I independently reconstructed all 100 seeds at k=14 using Python's random generator, mirrored alternate selected points, and recomputed fits with SciPy's joint Theil–Sen and hierarchical Siegel methods. Across the 600 geometry/seed/method results the maximum absolute discrepancy in working-range RMSE was zero at stored float precision. With all outliers on one side, Siegel won 100/100 with median paired improvement 2.678893. Mirroring selected points while preserving signed response shifts gave 42 wins and a median difference of −0.000631. Mirroring while preserving the wrong line instead gave 100 wins and a median improvement of 1.994785. These are post-hoc sensitivity arms. They narrow the interpretation of H2 to its specified contamination pattern. The study still uses synthetic, homoscedastic response noise with x known exactly.

Reviewed SHA-256 values: calibration.py `266e16335091f5a13a48edf01b9f1bedde4f3c7597d2fbd68a34beffc93b6f9e`, sensitivity.py `24812f8f6ad4bb5ec444562f2b37c908d34ea45444f7677cd3d8456cb66a730f`.

**Signed /root/history. Final literature and numerical inference verdict: pass.** The sensitivity addresses the requested leverage geometry challenge. At this frozen commit the README still presents V0/V1 and the original one-sided scope. I flagged the missing post-hoc result and reproduction entry for the integration lead.
