# OCR Jury independent final review

**Pass.** An unread line now enters the default editorial queue and exports as `needs-review`. An editor can restore missing text or explicitly confirm a legitimate blank. The new audit counts lost reference characters even when every observed column was accepted.

Reviewer task `/root/file_release` · Project `20261201-b50fa832-P16` · Reviewed source `ae4e06cddb776710924cc88531f8f09b9e7ee8da`. Runs on 2026-12-02 between 02:08 and 02:12 UTC used Linux x86_64, CPython 3.12.14, Pillow 13.0.0, Tesseract 5.5.0 and Leptonica 1.84.1.

| Check | Decision and observed output |
|---|---|
| Full suite | Pass. `python -B -m unittest -v` ran 15 tests in 3.041 s, all passed. Tests included older saved sessions, held-out document isolation, retained provenance, multi-source ablations, high-support deletions and low-support readings. |
| Exact V1 lost-line case | Pass. I retrained with `corpus/transcripts.tsv`, decoded the original independent two-line TSV and used default `inspect`. It displayed `proof-17 / 01` and `REVIEW [no-observations]`. The exported row had empty text, status `needs-review` and both draft column counts zero. |
| New multi-document editorial edge | Pass. Four review rows in A/B/C shared leading-zero line IDs across documents. Three had no observed characters. I restored `第七頁` to A/001 and explicitly confirmed an empty B/001. Export retained `human-reviewed` for each, `automatic` for the unanimous B/002 “Été”, and `needs-review` for untouched C/001. Only C/001 remained in the pending queue. The two edits retained their before/after values, editor and reason alongside the original empty decision lists. TSV SHA-256 `d2d5c7ed3ec58fdee7524f6ddbc76a97fb68b194fa5f514e0839befeec935642`. |
| V3 audit edge | Pass. The frozen model's audit on those four test rows counted one automatic line, three deferred lines, three accepted columns with zero errors and three unmatched reference characters. For the wholly blank C document, accepted-column coverage and deferred CER were JSON null. All three Chinese code points contributed to the pooled omission count. |
| Actual extra OCR acquisition and scoring | Pass. Re-running all nine Tesseract readings of the crop experiment produced the same TSV bytes as the shipped data, SHA-256 `9b9cceedbc689b2d9499d7b4c12d4b37325178e89d7d91510ac3d9e696ffd747`. Recomputing the crop audit yielded the shipped JSON byte for byte, SHA-256 `6c1b4b415b85ceec5a12d0ad2e5cc48a387f1e2331133a3c05bc91d89fcca2b2`, with two no-observation lines and 17 unmatched reference characters. |

The independent harness ran as `python -B /tmp/file-release-20261202/P16b/probe.py` in the frozen project directory. Representative reproduction commands follow. Acquisition needs the documented font and English Tesseract model. The editorial commands use the standard library.

```sh
python -B jury.py train corpus/transcripts.tsv model.json
python -B jury.py decode model.json /tmp/rmedia_v1/novel.tsv session.json
python -B jury.py inspect session.json
python -B jury.py export session.json draft.tsv
OMP_THREAD_LIMIT=1 python -B corpus/crop-check/recognize.py scans
cmp scans/lines.tsv corpus/crop-check/lines.tsv
python -B jury.py audit model.json scans/lines.tsv scored.json
cmp scored.json evidence/crop-audit.json
```

No open finding from these checks. The queue needs an input row for each line. The controlled image and Unicode tests establish editorial behavior on supplied records. Their results cannot estimate accuracy on naturally aged documents or discover line IDs absent from the inputs.

