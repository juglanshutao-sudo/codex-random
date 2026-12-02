# Plural Bridge independent release retest

Project 20261201-3b56c536-P05. Reviewer /root/review_tools. Immutable commit ee2827f426d962a25aca3bb78b18ed20f09b4f65. Tested 2026-12-02 on Linux x86_64 with CPython 3.12.14.

**PASS. Release sign-off for the tested scope. The original release blocker is closed. Open findings: none.**

The original blank-separated fuzzy-entry fixture now produces one fuzzy entry. Both slots in review.json say source_fuzzy. polib independently reads the original flags and the exported c-format and fuzzy flags, and the compiled candidate returns untranslated source words through GNUTranslations as expected. The clean permutation still returns the same French strings as the original at counts 0, 1, 3, 88,001 and 100,000,000. A fresh fuzzy-header variant also returns exit 2, names the header, and leaves no export. The earlier distant-exception and unsupported multiplication cases passed. All 11 project verification tests passed.

Fuzzy-signaling and runtime lookup are consistent for the supported grammar and the tested UTF-8 catalogs. These tests do not validate linguistic quality.

## Reproduce

The independent tests ran from a fresh Git archive and wrote their fixtures to temporary directories. Exact subprocess invocations, observed output and raw evidence accompany this review.

```sh
mkdir -p /tmp/review-tools-ee2827f4
git -C /workspace/20261201-3b56c536 archive ee2827f426d962a25aca3bb78b18ed20f09b4f65 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-ee2827f4
cd /tmp/review-tools-ee2827f4/projects/*--p05
python -B verify.py
python -B /workspace/scratch/reviews/P05/review_tools/probe.py
python -B /workspace/scratch/reviews/P05/review_tools/header-ee2827f4.py
```

[suite-ee2827f4.txt](suite-ee2827f4.txt) · [independent-ee2827f4.txt](independent-ee2827f4.txt) · [header-ee2827f4.txt](header-ee2827f4.txt)
