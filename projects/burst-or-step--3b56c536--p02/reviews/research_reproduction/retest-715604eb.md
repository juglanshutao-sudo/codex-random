# Reproduction and counterexample retest

**Project** P02 · 20261201-3b56c536-P02  
**Reviewed commit** `715604ebd399dfabb9732cadd137c14b8f400fdf`  
**Reviewer** `/root/research_reproduction`  
**Verdict** PASS. No open release-blocking findings in this review scope.

## Results

The saved sensitivity JSON correctly describes the Cartesian product of three penalties, three caps, two pulse levels, twelve durations and 24 noise seeds. It exactly covers the 5,184 unique observation keys, identifies the artifact condition and capped-squared loss, and omits the incompatible single cap and penalty. The three sensitivity files match the published bytes. I reconstructed the majority duration from observations for every cell and derived the noiseless prediction as the first integer duration whose fit saving strictly exceeds two penalties. Sixteen tested predictions matched. Two thresholds remained unobserved through duration 12 and had analytical prediction 13.

I compared classifications on 48 randomly selected records against a separate exact dynamic program that evaluates every possible previous cut and grid level. All event-hit, persistent-hit and extra-cut fields agreed. On a one-sample zero-level record, input 2^-538 returned status 2 and reported positive objective underflow. Input 2^-537 returned objective 5e-324; exact zero returned 0.0. The release verifier also reproduced the 816 original study rows. The sweep shows sensitivity for fixed amplitudes, location, noise and seed block. The support covers tested threshold crossing and right-censoring. It does not determine a physical cause for a fitted pulse.

## Executed commands

The archive, verifiers and reviewer runs used CPython 3.12.14 on Linux x86_64. P03 used mpmath 1.3.0 for the reviewer oracle and Matplotlib 3.10.8 to inspect the alternate chart. Each command below completed successfully. Additional CLI invocations, including intentional failures, are recorded in the linked reviewer script.

```bash
git -C /workspace/20261201-3b56c536 archive 715604ebd399dfabb9732cadd137c14b8f400fdf projects/panel-rank-weighting--3b56c536--p01 projects/burst-or-step--3b56c536--p02 projects/rounded-bootstrap-coverage--3b56c536--p03 projects/tree-route-stretch--3b56c536--p04 | tar -x -C /tmp/reproduction-final-Cruuvu6O
cd /tmp/reproduction-final-Cruuvu6O/projects/burst-or-step--3b56c536--p02
python3 -B sensitivity.py /tmp/reproduction-final-Cruuvu6O/p02-sensitivity
python3 -B verify.py
python3 -B /workspace/scratch/reviews/P02/research_reproduction/v3-oracle.py /tmp/reproduction-final-Cruuvu6O/p02-sensitivity
python3 -B /workspace/scratch/reviews/P02/research_reproduction/final-design.py /tmp/reproduction-final-Cruuvu6O/p02-sensitivity
```

[Reviewer code](v3-oracle.py) · [Raw reviewer observations](final-oracle.log) · [Verifier output](final-verify.log) · [Study output](final-entry.log) · [Protocol reconstruction](final-design.py) · [Protocol result](final-design.log)

Signed by `/root/research_reproduction` on 2026-12-02 UTC.
