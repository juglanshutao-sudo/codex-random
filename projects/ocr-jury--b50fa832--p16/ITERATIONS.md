# Iterations

## V0 · Does the alignment preserve the source evidence?

We implemented unit-cost Levenshtein traceback, anchored the alignment on the first transcript, and aligned insertion runs between the other two transcripts. We ran spike.py only on training documents. All three source projections reproduced the input on all 21 lines. The 984 aligned columns contained 28 disputes, 10 involving a gap. Uniform voting made five training edits compared with six for the gray pass. See evidence/spike.txt. The small number of disagreements means a held-out result may turn on one character. A unanimous OCR mistake can pass without a dispute. These observations motivated preserving complete lines for editing and evaluating both coverage and CER.

## V1 · Fit locally, reconcile, inspect, save, evaluate

Added training-only confusion counts, calibration-only source and threshold selection, a full matrix of held-out baselines, atomic session snapshots and an editable audit trail. The three-pass channel scored 3 edits on 414 characters compared with 4 for both baselines. This came from D12 alone. Every two-pass subset lost to its preselected single source. The policy accepted every primary-test decision, including three wrong choices. The D11 line-three demonstration corrects an rn/m failure with a reason and preserves source offsets in the draft. The 11 tests exercise alignment, leakage, model sensitivity and the actual CLI. Inputs, raw output and named limitations are in the README.
