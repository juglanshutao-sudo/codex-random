# Iteration record

## V0 · Can peripheral observations isolate the mirrors?

**Goal.** Disprove unique observability before writing a campaign if any assignment has an identical full boundary map. Test all assignments in one single mirror, a densely filled 2 × 2 box, and a sparse rectangle.

**Change and experiment.** Implemented an independent connected-component model of tile faces. Ran `python3 scripts/probe.py` and preserved [complete outputs](evidence/v0.json). The single socket gives two distinct maps and correct handedness. The sparse rectangle gives eight different maps. The full square gives 12 maps from 16 assignments, with five indistinguishable arrangements in one class.

**Remaining.** Separate targets that admit an exact proof from deliberately ambiguous targets. Develop a walk-based tracer and a hint that never reads the hidden answer.

## V1 · Complete a deduction from a cold start

**Change.** Added three exhaustive-checked unique targets, one five-layout equivalence chamber, direct and reverse probe detection, a worst-case hint, a proof-aware guess validator, browser progress storage and scripted/interactive terminal play.

**Test.** Ran `python3 -B scripts/verify.py`. All 312 complete port maps agree with the V0 graph oracle. All layout assignments survive their own observations. Direct partition enumeration verifies 548 distinct survivor sets across the two policies and all single probes. A closed interior loop is detected. Repeated or invalid input, incomplete guesses, conflicting guesses and exact-versus-equivalent acceptance have executable checks. The CLI transcripts reproduce byte for byte.

**Visual inspection.** Played both unique and equivalent endings in Chromium, with a desktop keyboard run, touch probes on the 5 × 4 plate, reload persistence, reset/cancel and 320–1280 px width checks. Opened the actual 1280 × 900 and 390 px full-page captures. The mobile selector truncated the chamber title and a transient touch highlight obscured the hint control. Widened the responsive selector and replaced the tap highlight with a brief pressed-state treatment. Repeated the browser run and saved the new captures.

**Remaining.** The log names a conflicting port, but a player cannot yet see how a proposed mirror layout routes that ray. Black Box offers evidence-linked error feedback. A useful next step would let a player trace their own hypothesis against any recorded observation while keeping the true interior concealed.
