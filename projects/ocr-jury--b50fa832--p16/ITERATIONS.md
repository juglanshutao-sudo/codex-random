# Iterations

## V0 · Does the alignment preserve the source evidence?

We implemented unit-cost Levenshtein traceback, anchored the alignment on the first transcript, and aligned insertion runs between the other two transcripts. We ran spike.py only on training documents. All three source projections reproduced the input on all 21 lines. The 984 aligned columns contained 28 disputes, 10 involving a gap. Uniform voting made five training edits compared with six for the gray pass. See evidence/spike.txt. The small number of disagreements means a held-out result may turn on one character. A unanimous OCR mistake can pass without a dispute. These observations motivated preserving complete lines for editing and evaluating both coverage and CER.

## V1 · Fit locally, reconcile, inspect, save, evaluate

Added training-only confusion counts, calibration-only source and threshold selection, a full matrix of held-out baselines, atomic session snapshots and an editable audit trail. The three-pass channel scored 3 edits on 414 characters compared with 4 for both baselines. This came from D12 alone. Every two-pass subset lost to its preselected single source. The policy accepted every primary-test decision, including three wrong choices. The D11 line-three demonstration corrects an rn/m failure with a reason and preserves source offsets in the draft. The 11 tests exercise alignment, leakage, model sensitivity and the actual CLI. Inputs, raw output and named limitations are in the README.

## V2 · Recover an unread line from the editor queue

Replayed the independent reviewer’s two-line proof-17 input on the V1 entry points. Line 01 had three empty readings and appeared only in the export, marked automatic. The queue and export now apply the same line-level rule. A line with zero observations or an entirely empty consensus requires a page check even if zero columns fall below threshold. The editor can restore any text or positively confirm a blank. Both choices preserve original observations and require an editor and reason. The rule is derived when reading the session, so existing V1 sessions acquire it on replay. The original held-out matrix and serialized model remain reproducible. test_review.py covers both recovery and confirmation from a V1-format session.

## V3 · Route page checks and measure missed text at document scale

Added a mandatory-only editor queue scoped by document. It surfaces unread or completely suppressed lines before low-support character decisions, labels proposed deletions and removes confirmed lines from pending work. Added a separate labeled audit for per-document and pooled line coverage, wrong lines, CER by routing decision, accepted/deferred column errors and unrepresented gold on both calibration and test. This makes the cost of missing text visible even on pages with perfect accepted-column accuracy. The original experiment outputs and decision policy on nonempty lines are unchanged.

A new three-line original page/crop scenario, run after the frozen experiment with nine additional Tesseract passes, yielded 100% column coverage and accuracy but only 33.3% automatic line coverage. A clipped 17-character transcription and a genuine blank produced indistinguishable empty observations. The pending queue surfaced both. Correcting one and confirming the other produced two audited human reviews and left the clear line automatic. The exact corpus, generator, review history and audit are packaged. All 15 tests passed. The original matrix remains byte-identical (SHA-256 dd19310fb97f2701f4e41a237d23b544f500006520711360dbe09f121249c708), and an exported V1 session reproduced its original TSV exactly.
