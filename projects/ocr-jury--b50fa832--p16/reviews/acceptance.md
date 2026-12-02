# Independent V1 acceptance review · OCR Jury

**The V1 editorial queue requires changes.** The training separation, held-out counts and review history reproduced. An entirely unread line can be exported as automatic without appearing in the default inspection queue.

Reviewer `/root/r_media`, project `20261201-b50fa832-P16`, 2026-12-01 18:52–18:57 UTC. Snapshot `f04650be7e3793a89c9349723e9d541e8ffe10eb`, directory `projects/ocr-jury--b50fa832--p16`, tested from `/tmp/rmedia_v1/P16`. Linux 6.18.64, Python 3.12.14, Pillow 13.0.0, Tesseract 5.5.0. CLI editing and scoring used the Python standard library.

| Acceptance item | Independent result |
|---|---|
| Actual recognizer outputs and training isolation | Pass. Rebuilt all 108 OCR readings from the supplied originals in a fresh directory with `OMP_THREAD_LIMIT=1 python read_scans.py`. The new TSV matched the 36-line checked-in corpus byte for byte, SHA-256 `88b91b4efd561b29c07ace6e5724590ff6f12ad07818b861e270521bbde06e2a`. Train IDs were D01–07, calibration D08–09 and test D10–12. I replaced every test truth and every test reading with `Zz!` before running a second training job. Both serialized models had SHA-256 `8c1dd35569a3d5b6c27c6922f0184beb35cad2b660bfefa55d15020a0c17645a`. |
| Held-out evaluation and baselines | Pass for the three-page controlled experiment only. Eleven packaged tests passed. `python -B experiment.py > matrix.json` matched `evidence/evaluation.json` byte for byte, SHA-256 `dd19310fb97f2701f4e41a237d23b544f500006520711360dbe09f121249c708`. Independently recounted unit edit distances with a separate dynamic program over gold and the reported predictions. All four totals below agreed. |
| Provenance, real edit and export | Pass. On a new line with gray/binary/unsharp readings `Filed at No. 7`, `Filed at Na. 7`, `Filed at No.7`, inspection showed binary@10 = 'a', the other two @10 = 'o', and an unsharp gap at column 12. Another line was corrected from the empty string to `Seal 17.` via `jury.py edit`; the reviewed session preserved before/after, editor and reason. Export kept line ID `01` and emitted `human-reviewed`. Reusing the existing export path exited 2. |
| Review of empty OCR input | **Fail, medium.** Default inspection skips a line with zero aligned columns. Export labels it `automatic`, with 0/0 flags. Losing an entire line looks like successful recognition. An editor must know the missing ID in advance to find it, or inspect every line. |

| Active readings | Single / vote / channel edits, on 414 gold characters | Auto columns / all | Errors among auto columns |
|---|---:|---:|---:|
| Gray, binary, unsharp | 4 / 4 / 3 | 418 / 418 | 3 |
| Gray, binary | 4 / 4 / 6 | 414 / 414 | 5 |
| Gray, unsharp | 4 / 4 / 5 | 400 / 417 | 2 |
| Binary, unsharp | 8 / 8 / 9 | 404 / 417 | 4 |

The primary gain consists of one edit on D12. The primary cutoff was zero. The three-pass editor therefore auto-accepted three wrong columns. The results use three preprocessing variants of the same engine and controlled English scans. Every two-source run gave more errors than its baseline. These outputs support the narrow claim in the README.

## Replicate the lost-line case

Create the following TSV using tabs, retaining all trailing separators on the blank-reading row. This is the precise input used for the editorial counterexample.

```python
import csv
with open('novel.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n')
    w.writerow(['document', 'line', 'gray', 'binary', 'unsharp'])
    w.writerow(['proof-17', '01', '', '', ''])
    w.writerow(['proof-17', '02', 'Filed at No. 7', 'Filed at Na. 7', 'Filed at No.7'])
```

```sh
python jury.py train corpus/transcripts.tsv m.json
python jury.py decode m.json novel.tsv draft.json
python jury.py inspect draft.json
python jury.py export draft.json out.tsv
python jury.py edit draft.json proof-17 01 reviewed.json --text 'Seal 17.' --editor qa --reason 'Checked original scan.'
python jury.py export reviewed.json corrected.tsv
```

The default inspection printed only `proof-17 / 02`. Export printed `proof-17  01  [empty]  automatic  0  0`. On corresponding gold lines `Seal 17.` and `Filed at No. 7` passed to `jury.py evaluate`, the channel had 8 edits over 22 gold characters, 14/14 accepted columns, zero accepted column errors and 8 unmatched gold characters. The unmatched-gold metric is correct. Preserve it; add an explicit line-level no-observation condition to the editor and the exported status until a human accepts or corrects the line.

For an independent actual OCR input I printed the same two original lines on 240 × 48 px gray pages with Liberation Serif Regular size 26 at (12, 2), foreground 30 and background 245. I cropped the first image to its blank lower strip, y = 35…47, simulating a misplaced line crop. I applied gray, threshold 150 and autocontrast/unsharp variants and ran `tesseract INPUT stdout -l eng --psm 6` on each of six images. All three reads of the first line were empty. All three reads of the second were exactly `Filed at No. 7`. The tool exported both rows as automatic. The actual extra TSV had SHA-256 `e3511272be1d27ad8a63bababc94e3f5a989fc6f01d1f09a9b80a9f338381b76`. Temporary generator `/tmp/rmedia_v1/p16-imaging6.py`. A regression check should ensure an all-blank row is visible before human review, permits legitimate blank confirmation, and preserves the original decisions after correction.
