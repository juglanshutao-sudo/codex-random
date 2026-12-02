# Iteration evidence

## Pre-registration

A modular-press puzzle was prototyped, then a competing registry claim surfaced. The project pivoted to placing timed events to reconstruct a requested score. [Archived brief](preclaim.md) and [probe](../tests/preclaim-probe.py) document the discarded candidate. All gameplay in this release uses the temporal rules.

## V0 — Can a solver infer a temporal score?

Test a scheduler that preserves locked beats against independent exhaustive enumeration. Compare legal schedules for fixed onsets, echo intervals, repeats and beat lengths 5, 6, 7. The complete-plan oracle and incremental search returned identical answer sets for every target, with and without a first-slot lock. The 70, 218 and 688 legal schedules each produced distinct scores for these lengths. Runtime probes do not establish how quickly a human solves the puzzles. [Raw output](../evidence/v0.txt) · [Probe](../tests/probe.py).

## V1 — A playable and resumable campaign

Implemented six authored groves, an interactive three-bell plate, integer-count score matching, multi-note collisions, cooldown and tail checks, exact hints, editable slots, keyboard controls, visual and optional audio replay, progress storage and a catalogue. The JS engine was checked independently against complete schedules; browser automation took the normal UI through planning, failure, corrections, reload, all six completions and saved completion. Desktop, touch and reduced-motion paths were exercised. The implementer opened and inspected both initial screenshots at their actual sizes. The mobile intro currently joins two sentences after a suppressed break; record this for V2. Sound was exercised through the browser API and no audibility measurement was made.

[Engine results](../evidence/v1-algorithm.txt) · [Browser results](../evidence/v1-browser.txt) · [Desktop](../evidence/v1-desktop.png) · [Mobile](../evidence/v1-mobile.png) · [Completion](../evidence/v1-complete.png).

**Remaining at V1.** Independent feedback and fixes are pending. The six authored scores provide a finite campaign; V3 addresses repeat play against the generated-board comparison.

## V2 — Read a score on a phone

The independent P11 reviewer found the mobile intro joined its sentences, target outlines were too faint against empty cells, and the strike tally was discoverable only in the footer. Confirmed all three in the original screenshots. The author added the missing space, used stronger two-pixel target rings, reduced inactive dots, enlarged the mobile legend, and moved the target-strike and matched-note counts directly above the staff. The selected bell now always states its pitches, delay in beats and repeat interval. Over-target trial arrangements remain possible, and accessible pitch/beat counts remain present.

A fresh campaign run on an isolated V2 copy completed all six groves. The author opened the 390px and desktop screenshots. The mobile target rings, two-sentence introduction, bell instructions and strike tally were visible together. The blind observations and the reviewer’s original functional rerun are retained in the [independent report](../../_lab/batches/20261201-e903cee0/reviews/P05-independent.md). [Engine](../evidence/v2-algorithm.txt) · [Browser](../evidence/v2-browser.txt) · [Mobile](../evidence/v2-mobile.png) · [Desktop](../evidence/v2-desktop.png).

## V3 — Reconstruct a new score after the campaign

**Comparison gap.** After memorizing six authored answers, V2 offered the same scores on every return. The Hexcells Infinite publisher description identified authored progression plus generated puzzles as a more replayable structure.

**Implementation.** The atlas now accepts a numeric seed or chooses one randomly. A stable PRNG orders a bounded search over legal schedules, requiring all three bells and at least one doubled note. The resulting 7–10 beat score goes through the same solver, hints, visual/audio replay and completion check as the six campaign scores. Each edited seed keeps its own draft. Replay clears the current solved seed; campaign progress stays separately recoverable. Different seed numbers may lead to the same score.

**Verification.** Across seeds 1–512 and 999999, two independent generations per seed matched, all four lengths occurred, all candidate solutions were legal, and 416 distinct scores appeared. For one generated score at each supported length, a separate enumerator independently scored all complete legal sequences and matched the exact solver’s solution set. A frozen target protects the identity of seed 000412. The browser solved that challenge from actual hint text, checked a close/reopen, switched seeds and campaign mode, replayed the solved seed, rejected zero and opened a random seed. Desktop and touch captures were actually opened. The visible doubled-note target on the desktop and compact nine-beat strike row on mobile remained readable and actionable. A live Chromium analyser confirmed attack and delayed echo spectra on their correct beats, and zero amplitude during muted playback; machine-specific readings are preserved below. Speaker hardware and listening perception were outside these checks.

[Seeds](../evidence/v3-seeds.txt) · [Engine](../evidence/v3-algorithm.txt) · [Campaign browser run](../evidence/v3-browser.txt) · [Wild browser and audio measurements](../evidence/v3-wild-browser.json) · [Desktop challenge](../evidence/v3-wild.png) · [Mobile challenge](../evidence/v3-wild-mobile.png).
