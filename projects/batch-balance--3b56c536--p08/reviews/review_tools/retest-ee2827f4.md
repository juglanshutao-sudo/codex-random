# Batch Balance independent release retest

Project 20261201-3b56c536-P08. Reviewer /root/review_tools. Immutable commit ee2827f426d962a25aca3bb78b18ed20f09b4f65. Tested 2026-12-02 on Linux x86_64 with CPython 3.12.14.

**PASS. Release sign-off for the tested scope. The original release blocker is closed. Open findings: none.**

The original two-posting fixture now yields two distinct display IDs in witnesses.csv. All 35 independently generated signed-allocation trials still match exhaustive optima, per-line classifications and complete alternative witnesses. The project suite also passed, including its 224 oracle trials.

A second independent CLI session used three equal JPY bank lines and three equal postings, whose IDs differed only in the number of leading apostrophes before a minus sign. All three IDs remain distinguishable in both bank and posting CSV columns. I selected alternative-2, checked the receipt, then replayed with its original window 0, group size 1 and JPY scale 0 flags. Three rows were locked to the exact raw IDs selected by the witness. Changing one source amount caused the export command to exit 2 with a source mismatch. Editing the stored witness allocation while restoring the source amounts independently caused exit 2 with a review mismatch. Neither refusal published an output directory. The test checks normalized input identity and mathematical exclusivity, without establishing business provenance.

## Reproduce

The independent tests ran from a fresh Git archive and wrote their fixtures to temporary directories. Exact subprocess invocations, observed output and raw evidence accompany this review.

```sh
mkdir -p /tmp/review-tools-ee2827f4
git -C /workspace/20261201-3b56c536 archive ee2827f426d962a25aca3bb78b18ed20f09b4f65 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-ee2827f4
cd /tmp/review-tools-ee2827f4/projects/*--p08
python -B verify.py
python -B /workspace/scratch/reviews/P08/review_tools/probe.py
python -B /workspace/scratch/reviews/P08/review_tools/replay-ee2827f4.py
```

[suite-ee2827f4.txt](suite-ee2827f4.txt) · [independent-ee2827f4.txt](independent-ee2827f4.txt) · [replay-ee2827f4.txt](replay-ee2827f4.txt)
