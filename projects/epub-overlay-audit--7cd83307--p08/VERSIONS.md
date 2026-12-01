# Development record

| Stage | Version and SHA-256 | Goal and change | Verification and remaining issue |
| --- | --- | --- | --- |
| V0 | 0.1 · checks/v0_subtree.py · 7c9a1a7486cb2f1005f29c654608c1c89e5e7af0df76b7ac52d70993e8832ec3 | Determine if a parent and inline child can be mapped to the correct text while preserving tails. | [Probe output](evidence/v0.json) recovers five runs, parent [0,4), child [1,2), repeat “one” and omitted “Fin.”. It reads an in-memory fragment. |
| V1 | 1.0 · atlas.py · 730c73a047b3404e53c53278c721300bed0a7f84abc58fe2d2ea3ece957c1027 | Follow EPUB package, spine and nested SMIL into a phrase and clip atlas. Track covered and recorded text, overlaps, reading order and duration mismatches. | Eight CLI test groups passed. Clean JSON contains three passages and nine seconds. Broken JSON has two errors, four warnings and an unknown total. FFprobe identified the packaged MP3, with container duration 9.072 seconds including encoder padding. [Checks](evidence/v1-checks.txt). Validation currently uses original fixtures. |
