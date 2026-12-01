# 异读校本 · OCR Jury

OCR Jury lets a digitization editor compare two or three readings of the same printed line, trace a disputed character to its position in each source, and save a correction with a reason. A local statistical model learns each source's recurring substitutions, insertions and omissions from corrected lines. Python 3.9+ and its standard library run the entire editing and evaluation workflow offline. Verified with Python 3.12.14 on Linux.

![Controlled scan of document D11, line 1](corpus/example-D11-line1.png)

In the example, two passes read *moming*, but the unsharp pass retains *morning*. The model selects the more frequent error. The editor can inspect the original readings, replace the entire line, and preserve the earlier suggestion. See the [editor transcript](example/editor-view.txt) and [corrected export](example/corrected.tsv).

## Try it on the supplied documents

Run these commands inside this directory, in a shell with Python 3. Use a fresh temporary directory because each command creates a new output. The tools preserve existing files and can run without a network connection.

```sh
out=$(mktemp -d)
python3 jury.py train corpus/transcripts.tsv "$out/channel.json"
python3 jury.py decode "$out/channel.json" example/inbox.tsv "$out/draft.json"
python3 jury.py inspect "$out/draft.json" --document D11 --line 3
python3 jury.py edit "$out/draft.json" D11 3 "$out/reviewed.json" \
  --text 'We will compare both readings in the morning.' \
  --editor demonstration --reason 'Checked the controlled source text; unsharp preserves the rn in morning.'
python3 jury.py export "$out/reviewed.json" "$out/corrected.tsv"
cat "$out/corrected.tsv"
python3 jury.py evaluate "$out/channel.json" corpus/transcripts.tsv "$out/report.json"
python3 -m json.tool "$out/report.json"
```

The draft and reviewed JSON each retain the original decision at every column. The model SHA-256 identifies the exact file that produced them. Review history stores each replacement, previous text, editor and reason. Pass the latest reviewed session to the next edit. A reviewed line can include characters missing from every OCR pass. An unchanged line can also be marked reviewed by giving its current text.

## Bring your own lines

Use UTF-8 tab-separated tables. Match scans by document and line before training. Line IDs are strings, so leading zeros matter. The corpus illustrates the labeled input. The [inbox](example/inbox.tsv) illustrates the same format with the labels removed.

| Field | What to supply |
|---|---|
| document, line | Unique, nonempty pair identifying a single line. Retain reading order in the TSV for export. |
| source columns | Two or three distinct columns, each with a consistent acquisition pipeline. An empty field means the OCR produced a blank reading and supplies gap evidence. |
| truth | Exact transcription from the page, including meaningful case, punctuation, spacing and digits. Required for fitting and evaluation. |
| split | train, calibration, or test, with each document in exactly one partition. Fitting requires both train and calibration. Evaluation requires test. Decode accepts unlabeled rows. |

Supply custom names with `python3 jury.py train labeled.tsv model.json --sources scanA scanB scanC`. Input field lengths are capped at 512 Unicode code points per line or field, with no control characters. Align and normalize your source text consistently upstream. The tool measures Unicode code points; the supplied English corpus is ASCII in its reference text.

Run `inspect SESSION` for all lines with a source dispute or an abstention. `--all` also shows complete readings and unanimous lines. The bracketed index is a zero-based alignment column. Each source label points to a zero-based offset in its own raw line. An empty string and absent offset identify a gap. REVIEW means the decision falls below the threshold learned from calibration pages. Advisory disagreements are available even when the threshold automatically accepts every decision. These decisions always describe the **draft**. The exported human-reviewed status applies to the updated whole line.

## Model and scoring

The first source anchors a global unit-cost Levenshtein alignment. When two other sources both insert text at the same boundary, their insertion runs are aligned separately. Diagonal, deletion and insertion form the deterministic traceback tie order. Source order affects alignment and voting ties.

Training aligns each source to gold and counts observed code points conditional on gold and source. For gap rows, a gold boundary produces an empty observation when the source inserts nothing, or one observation per inserted symbol. A row is smoothed with four observations' worth of a source-wide identity/error distribution, estimated from labeled non-gap positions. Gold counts with add-one smoothing give relative character priors. The gap prior counts positions of alternative insertions. At inference, candidates are the actual readings at each aligned column, including a gap if observed. The decoder maximizes the prior times each source's conditional likelihood. Normalizing relative scores after taking the Nth root for N sources tempers the contribution of correlated evidence.

The displayed weight is support **among these observed alternatives**. A unanimous reading has weight 1 even when every source is wrong. Two calibration documents select a cutoff for deferral from a fixed grid. An accepted character, an accepted gap, and a gold character absent from the entire alignment are reported separately where applicable. The calibration target is an empirical 1% error cap among accepted columns. It gives no out-of-sample guarantee. Read the [frozen protocol](PROTOCOL.md) for denominators, tie rules and the pass criterion.

## Held-out experiment

The 36 lines come from 12 original mock archival documents, rendered with controlled noise. Every hypothesis is a real Tesseract recognition of the scan, using a different preprocessing pass on that same scan. The dataset contains no naturally aged documents. Seven documents trained the channel, two selected the review threshold and the single-source baseline, and three were reserved for scoring. The calibration gray/binary tie was resolved in favor of gray by the frozen order.

| OCR passes | Selected single | Single edits | Vote edits | Channel edits | Auto columns / all | Accepted errors |
|---|---|---:|---:|---:|---:|---:|
| Gray, binary, unsharp | gray | 4 | 4 | 3 | 418 / 418 | 3 |
| Gray, binary | gray | 4 | 4 | 6 | 414 / 414 | 5 |
| Gray, unsharp | gray | 4 | 4 | 5 | 400 / 417 | 2 |
| Binary, unsharp | binary | 8 | 8 | 9 | 404 / 417 | 4 |

All edit counts use 414 gold characters on nine held-out lines. In the three-pass run, the channel made 3/414 edits (0.72% CER) compared with 4/414 (0.97%) for either baseline. The difference is one edit on D12. The channel recovered *510* and *narrow* together where voting and gray each got one wrong, but retained *rol!* for *roll*. D10 was error-free for all three methods. On D11 the *rn* → *m* collapse cost each method two edits. The primary cutoff was zero, with three erroneous columns among 418 automatically accepted. Every two-pass run lost to its selected single source. This small controlled test supports a descriptive one-edit improvement for the three-pass case only.

Correlated recognizer errors, unseen combinations, layout errors, long grapheme clusters, language context and merged or split lines remain open. Two-source voting breaks every disagreement in favor of the first source. The software does not infer line boundaries, run a dictionary, or recover a character absent from every hypothesis. A missing character can still be restored in the editor. See the [raw experiment matrix with all held-out cases](evidence/evaluation.json).

## Reproduce and inspect

```sh
python3 -B spike.py
python3 -B -m unittest -v
python3 -B experiment.py > "$out/evaluation.json"
cmp "$out/evaluation.json" evidence/evaluation.json
```

The evaluation file includes every nonidentical output and each document's individual source edit counts. The test suite covers repeated characters, offset reconstruction, indel scoring, empty strings, duplicate IDs, overlap between partitions, held-out-label isolation, learned source preference, review history and protected outputs. Python tests and CLI operations need no third-party packages. The [iteration record](ITERATIONS.md) links each stage to its observations.

To regenerate the 108 OCR readings, copy `corpus/read_scans.py` and `corpus/originals.txt` to an empty temporary directory and run the copied script. It writes the TSV and two example scans beside itself. This optional acquisition step used Pillow 13.0.0, Tesseract 5.5.0, Leptonica 1.84.1, eng.traineddata SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`, and Liberation Regular Serif, Sans and Mono. Supply an alternate font directory with `--fonts`. See [corpus provenance](corpus/README.md).

## Context and attribution

- Digitization workflows already use multiple OCR readings, confidence voting and post-correction on PAGE documents. This CLI serves the narrower case of already paired lines and batch-local labels. Its model is inspectable as character counts and needs no PAGE infrastructure. [OCR-D workflow steps 15–16](https://ocr-d.de/en/workflows)
- Dong and Smith's multi-input attention model used repeated historical book and newspaper text for OCR correction. Their experiments establish a real use for competing readings under a different data and modeling regime. No published performance figure is used as a baseline here. [Dong & Smith, ACL 2018](https://aclanthology.org/P18-1220/)
- OCR-D defines insertion, deletion and substitution costs and emphasizes representative ground truth. Here CER uses raw reference length as denominator with unit costs and micro-averaging by document character count. [OCR-D quality assurance](https://ocr-d.de/en/spec/ocrd_eval)
- The reference text, scan generator and rendered corpus were created for this project. The readings were produced by upstream Tesseract (Apache-2.0), English trained data, Pillow (HPND), and Liberation fonts (SIL OFL 1.1). Font and engine binaries are installed separately. [Tesseract](https://github.com/tesseract-ocr/tesseract) · [Liberation Fonts](https://github.com/liberationfonts/liberation-fonts) · [Pillow](https://github.com/python-pillow/Pillow)
