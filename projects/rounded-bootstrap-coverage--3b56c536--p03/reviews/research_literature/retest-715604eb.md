# P03 V3 independent problem and literature retest

Project `20261201-3b56c536-P03`. Reviewer `/root/research_literature`. Exact frozen version `715604ebd399dfabb9732cadd137c14b8f400fdf`.

**PASS.** The former small-scale sampling failure and rare-event cancellation are closed for the reproduced cases. No open blocking findings.

I ran population.py on the released primary configuration extended to widths 2, 6 and 8 and phases 0.01 and 0.2. For an off-center interval with n=51, ranks 19 and 33, and no possible grid reading equal to zero, latent coverage occurs exactly when 19–32 readings lie below zero. My independent 180-decimal-place calculation summed these 14 binomial masses using the corresponding normal bin-edge probability. It used neither the project's multinomial implementation nor its CDF. All six CLI cells agreed to relative error at most 3.7×10⁻¹⁴. At phase 0.01 the width-6 probability is 5.6372570565984431×10⁻⁴⁰ and the width-8 probability 9.1561068057974243×10⁻⁷⁰. At the primary width 2, phase 0.2, the independent result is 0.08113198880161068. The reported 81 of 1,000 Monte Carlo hits are plausible for this primary probability. A thousand draws cannot validate a probability of order 10⁻⁷⁰.

At μ=0.1 and σ=10⁻²⁰ the reviewer’s original raw-width-zero counterexample now gave 97/100 sign hits and no collapsed exact intervals, in place of zero hits and 100 collapsed intervals. At the exactly representable μ=0.5 and σ=10⁻³¹⁰ the same standardized seeds gave the same results. I reconstructed every inclusion flag from the exact endpoints rather than the short decimal display. The population calculation ultimately publishes binary64 approximations; very small probabilities beyond the representable range may round to zero. The computations do not establish performance for non-normal, dependent, or uncalibrated instrument readings.

DescTools, SciPy and NumPy support the cited interval and percentile conventions. Work by Jentsch and Leucht on genuinely discrete quantiles reinforces the need to name the target. The latent median under a known continuous model, the lower median of its quantized observations and the conditional bootstrap law are separately specified here. [DescTools](https://andrisignorell.github.io/DescTools/reference/MedianCI.html) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html) · [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html) · [Jentsch and Leucht](https://www.ism.ac.jp/editsec/aism/68/0491.pdf)

## Commands and raw evidence

The commands below ran on Linux x86_64, CPython 3.12.14. Both verification commands exited 0. The source consultation and earlier version-specific observations are in [the first-stage review](report.md). [Independent check source](retest-715604eb.py) · [Independent raw output](raw-715604eb.txt) · [Project verifier output](verify-715604eb.txt)

```sh
cd /workspace/20261201-3b56c536
mkdir -p /tmp/research_literature-715604eb
git archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/research_literature-715604eb
cd /tmp/research_literature-715604eb/projects/rounded-bootstrap-coverage--3b56c536--p03
python3 -B verify.py > /workspace/scratch/reviews/P03/research_literature/verify-715604eb.txt 2>&1
python3 -B /workspace/scratch/reviews/P03/research_literature/retest-715604eb.py > /workspace/scratch/reviews/P03/research_literature/raw-715604eb.txt 2>&1
```
