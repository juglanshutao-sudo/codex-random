# P03 methods and implementation review

Project ID `20261201-3b56c536-P03`. Reviewer `/root/research_methods`. Immutable commit `927b8bdf95d70cd4c172d465c138821d4e919fa3`. First review, 2026-12-01. CPython 3.12.14, Linux 6.18.64 x86_64. Matplotlib 3.10.8 for figure inspection.

**CHANGES REQUESTED.** The registered result passes an independent theoretical check. One medium-severity model/CLI issue and one low-severity plotting issue affect alternate runs.

**Medium · an unrounded location-scale model can acquire ties and lose all nominal coverage.** With 20 replicates, seed 42, n=7, width 0, phase 0, location 0.1 and scale 1e-20, the CLI reports 0/20 raw sign coverage, 20/20 collapsed intervals and duplicate fraction 6/7. All exported endpoints and the printed target for the first record equal 0.1, yet its coverage flag is zero. With the same seeds and standard-normal parameters, the same sign statistic covers in 20/20 and never collapses. A positive affine transformation of the same continuous draws must preserve raw median coverage. Generating a normal variate with binary64 mean and scale loses the fluctuations before conversion to fractions. Comparison then uses the original exact decimal median. A standard-normal draw followed by exact rational scale and location would preserve order and coverage. Export enough precision to audit the target and endpoints, or give an explicit diagnostic for such configurations. See independent.md and independent.log.

**Low · alternate data can produce an empty plot presented as the result.** Providing the documented alternate sample sizes 7 and 25 to the simulator and its resulting summary to the figure renderer silently produced a 49,584-byte PNG. Axes were titled n=15 and n=51 and all six plotted coverage series had zero points. The supplied main PNG correctly presents its data. For alternate input, plot the observed settings and original units, or fail visibly with a clear description of the accepted input. The lower replication count in this quick check does not determine any axis or subset. See alternate.md and alternate.log.

For n=51 and ranks 19/33, I calculated the coverage probabilities directly from two binomial tails under the Gaussian CDF. Exact expectations were 0.95112611 (raw latent), 0.08113199 (shifted-grid latent), and 0.99999997 (shifted-grid rounded median). Main observations were 0.948, 0.081, and 1.000. For the 1,000 paired seeds, (raw, rounded) hit counts were (0,0)=36, (0,1)=16, (1,0)=883 and (1,1)=65, giving loss 0.867 and paired SE 0.012143. Both methods see the same draws. Sign and percentile ranks coincide at the two registered sample sizes, so they provide a rank-calculation control but no independent estimator contrast there. Half-bin expansion has its stated deterministic inclusion property under this quantizer. An even sample size failed cleanly. The main figure and interval calculations are scoped to this nearest-center instrument and Gaussian law. NumPy, SciPy and DescTools are comparisons of conventions, not participating implementations.

## Commands and raw evidence

I used an isolated git archive and read the assigned frozen brief, README, model/CLI code and protocol. No project source was changed. The study output directories are outside the archive's project directories.

```sh
git -C /workspace/20261201-3b56c536 archive 927b8bdf95d70cd4c172d465c138821d4e919fa3 -- projects _lab/batches/20261201-3b56c536/briefs/P0{1,2,3,4}.json | tar -x -C /tmp/research-methods-UpeFfc
cd /tmp/research-methods-UpeFfc/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B study.py --out /tmp/research-methods-UpeFfc/p03-run > /workspace/scratch/reviews/P03/research_methods/command1.log 2>&1
python3 -B verify.py > /workspace/scratch/reviews/P03/research_methods/command2.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P03/research_methods/independent.md | bash > /workspace/scratch/reviews/P03/research_methods/independent.log 2>&1
sed -n '/^python3 -B - <<.PY.$/,/^PY$/p' /workspace/scratch/reviews/P03/research_methods/alternate.md | env MPLCONFIGDIR=/tmp/research-methods-UpeFfc/mpl XDG_CACHE_HOME=/tmp/research-methods-UpeFfc/cache bash > /workspace/scratch/reviews/P03/research_methods/alternate.log 2>&1
```

All top-level commands exited 0, including the independent drivers that asserted intentional invalid-input exit codes. Each redirected file preserves raw stdout and stderr. The independent Markdown files contain executable command bodies and inputs. The author verifier was used as a reproduction check alongside the independent experiments.
