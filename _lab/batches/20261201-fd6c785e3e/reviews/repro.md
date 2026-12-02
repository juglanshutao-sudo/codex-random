# Independent replication and counterexamples · P01–P04

Reviewer `/root/p05`, responsible for separate P05 only, did not design or implement P01–P04. Subject revision for every section is **05044ed6088875280851b77d40713e2e2d67d918**. Review performed 2026-12-02 UTC, Debian 13, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0. I read the projects’ charters, protocols when present, implementation, raw schemas and reports, then ran fresh full reproductions and separate probes on an archive of that revision. I did not edit subjects or use their working trees as evidence. Scope is numerical and operational replication; literature novelty, clinical use, and hardware performance are outside this review.

```sh
mkdir -p /tmp/review-repro
git archive 05044ed -- rate-reversal--fd6--p01 stopping-ledger--fd6--p02 counter-eclipse--fd6--p03 disparity-horizon--fd6--p04 | tar -x -C /tmp/review-repro
python -B scripts/repro/challenge.py /tmp/review-repro
```

The last command is run from the review directory. The probe source, reproduction instructions and measured standard output are under `scripts/repro/`.

## P01

**Passed in the prespecified finite population.** From `rate-reversal--fd6--p01`, ran `python3 -B -m unittest -v` (7 passed), `python3 -B reversal.py analyze examples/reversal.csv` and `analyze examples/missing.csv`. The complete example returned crude −43/110, standardized +1/10; the missing example gave [−7/20, 3/20]. Ran `python3 -B reversal.py study ../p01-rerun`; `diff data/trials.csv ../p01-rerun/trials.csv` and the equivalent summary JSON comparison found identical bytes. The trial CSV SHA-256 is `334d03a65e180e4efdb0181a41c6e76ca52a082fd59c699e37b1339f430a3cd0`.

The independent probe reconstructed each of 7,500 rows’ full-data contrast from its four numerators and tried all five registered values in the masked cell. Every published lower/upper endpoint equalled the extrema. The 1,460 positive and 1,460 negative calls all matched the pre-mask truth; 4,580 abstained. On a different multi-missing table with fractions 11/17 and 6/17, plus a doubly missing zero-weight stratum, independent extrema were −167/357, 190/357. Swapping A/B, doubling all target weights and reversing row order negated and reversed the interval as required. The 6,880 denominator in the secondary directional-retention result counts strict signed *zero-fill calls*, while 6,832 trials have strictly directional truth. The charter distinguishes those denominators; the primary 2,920/7,500 result is unaffected.

## P02

**Passed for the specified independent Bernoulli model.** From `stopping-ledger--fd6--p02`, ran `python3 -B -m unittest -v` (7 passed), `python3 -B experiment.py --out ../p02-rerun`, `python3 -B oracle.py > ../p02-rerun/oracle.csv` and `python3 -B stopping.py replay --file evidence/path.txt --first 10 --every 1 --benchmark .5`. Replayed trajectory and all five regenerated files (conditions, crossings, oracle, path, trajectory) matched the frozen evidence byte-for-byte. 15 condition rows, 510 look-level crossing rows and 90 exact oracle rows. SHA-256 of conditions.csv is `4e9d0c8519e9a33130037958f5b84412151b30bbb890782a28dda88acd07f9b7`. Fair-coin daily-look CP 0.208268244496 vs mixture 0.019701829563. Path replay stops CP at draw 10 and includes the benchmark at draw 11.

Independent countercheck used CP endpoint inversion with SciPy beta quantiles and Jeffreys mixture log-beta, enumerating all 2,048 ordered paths at p=.37, alpha=.08, looks 2,5,7,11. Independent CP ever, mixture ever, and mixture at CP stop were 0.06553815349568137, 0.015354199527573092 and 0.007966031990493307. Max absolute difference from ledger 3.33e−16; largest CP endpoint difference over all checked sufficient statistics 1.78e−15. These checks verify that the common-stop quantity is distinct from each process’s ever-crossing event.

## P03

**Full experimental outputs reproduce; one CLI correctness defect requires correction and retest.** From `counter-eclipse--fd6--p03`: `python3 -B -m unittest -v` (9 passed), `python3 -B validate.py`, `python3 -B eclipse.py study --out ../p03-rerun`. Three comparisons against frozen trials.csv.gz, summary.csv and paired.json all matched byte-for-byte. SHA-256 of compressed trials is `62ea310b775426625a607c7171e105ce525580ea6a77822adea458a971de62e7`. The 5,280 trials span 53 cells. Paired correctness gains were +0.4986979166666667 over open-only and −0.0013020833333333333 against filtered-only. The second comparison supports the authors’ caveat.

Independent Lambert W reference on 512 logarithmically spaced y values (1e−120 to .367), checking both real roots, gave max relative discrepancy 5.54e−14. I independently evaluated the sign of the log-ratio by exact rational cross-products for the 4,798 published rows with two positive prefix counts. All agreed. None of those rows was an exact tie.

**Defect:** `python3 eclipse.py infer --open-count 2 --open-time 6 --filtered-count 7 --filtered-time 60 --nominal .35` reports dual `ok` and flux 3.4160708450004814e−16. Since 7/60 is identically (7/20)×(2/6), the log-ratio is zero; the protocol explicitly rejects nonpositive dual estimates. Intermediate division rounded the ratio upward. This is a valid ordinary bounded-integer input, so an analyst receives a false positive finite estimate. P03 owner should correct the near-equality decision without discarding genuinely positive values, add an exact tie and adjacent positive/negative cases, and rerun the archived study/review. The finite simulated primary result remains supported.

## P04

**Passed in the stated calibrated, known-noise stereo model.** From `disparity-horizon--fd6--p04`, ran `python -B -m unittest -v` (8 passed), `python horizon.py measure 1.5 --sigma 1 --focal 800 --baseline .12 --step .5`, and `python -B horizon.py study --out ../p04-rerun`. `diff -r evidence/full ../p04-rerun` found no difference. Counts file SHA-256 `7ccd933c53929d62b96ee2451dc1f72d0480993ab2777db89bb916f7b54e0901`. Scalar upper limits for inverse/expanded are unbounded, finite lower limits 27.74595/25.87626; delta is (0,147.62513]. Primary n=196,608, paired cells 169445/17349/403/9411, conservative lower bound 0.0838275, 0 flags over 1,188 count rows.

I also ran `python -B horizon.py study --trials 8192 --seeds 73 91 --out ../p04-fresh`. On these unseen seeds the primary inverse/delta coverages were .949279785 and .860839844, conservative lower bound .082210691, zero oracle flags. An independent deterministic midpoint integral over 400,000 Gaussian quantiles checked two off-grid noise/phase settings and the registered failure example. At r=.73,bias=.17,sd=1.2 the numerical inverse/delta probabilities were .89415/.497895. At r=9,h=.33,phase=.37,bias=−.2,sd=.78 they were .98484/.9921475; expanded .99379. The r=2,h=4,phase=.5 discrete grid yielded exactly zero for inverse and delta, versus .999935 for half-step expansion. Maximum absolute difference across these nine coverage comparisons was 1.66e−6. The project’s close-range and misspecification limits remain material; these tests supply no physical-camera validation.
