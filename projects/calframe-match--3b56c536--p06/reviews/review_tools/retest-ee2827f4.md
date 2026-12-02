# Calframe Match independent release retest

Project 20261201-3b56c536-P06. Reviewer /root/review_tools. Immutable commit ee2827f426d962a25aca3bb78b18ed20f09b4f65. Tested 2026-12-02 on Linux x86_64 with CPython 3.12.14.

**PASS. Release sign-off for the tested scope. The original release blocker is closed. Open findings: none.**

The original malformed SIMPLE fixture now yields exit 1 with a complete JSON audit. Two valid lights remain covered. Exactly one input_problems row names the corrupt file and explains the malformed primary. The process writes no traceback. Two valid mismatched-detector lights still share one acquisition target for each of three master types.

An independent writer created five 4×3 primary FITS frames. Four masters have identical dimensions, exposure and detector metadata. The legacy profile retains a four-way tie. Enabling the two origin coordinates and readout mode picks the sole true match, rejects shifted X and changed readout, and marks missing Y unknown. Eight project tests passed. This validates header compatibility in the selected profiles, without measuring pixel-level calibration quality.

## Reproduce

The independent tests ran from a fresh Git archive and wrote their fixtures to temporary directories. Exact subprocess invocations, observed output and raw evidence accompany this review.

```sh
mkdir -p /tmp/review-tools-ee2827f4
git -C /workspace/20261201-3b56c536 archive ee2827f426d962a25aca3bb78b18ed20f09b4f65 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-ee2827f4
cd /tmp/review-tools-ee2827f4/projects/*--p06
python -B tests/verify.py
python -B /workspace/scratch/reviews/P06/review_tools/probe.py
python -B /workspace/scratch/reviews/P06/review_tools/roi-ee2827f4.py
```

[suite-ee2827f4.txt](suite-ee2827f4.txt) · [independent-ee2827f4.txt](independent-ee2827f4.txt) · [roi-ee2827f4.txt](roi-ee2827f4.txt)
