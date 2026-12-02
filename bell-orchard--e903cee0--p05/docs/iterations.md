# Iteration evidence

## Pre-registration

A modular-press puzzle was prototyped, then a competing registry claim surfaced. The project pivoted to placing timed events to reconstruct a requested score. [Archived brief](preclaim.md) and [probe](../tests/preclaim-probe.py) document the discarded candidate. All gameplay in this release uses the temporal rules.

## V0 — Can a solver infer a temporal score?

Test a scheduler that preserves locked beats against independent exhaustive enumeration. Compare legal schedules for fixed onsets, echo intervals, repeats and beat lengths 5, 6, 7. The complete-plan oracle and incremental search returned identical answer sets for every target, with and without a first-slot lock. The 70, 218 and 688 legal schedules each produced distinct scores for these lengths. Runtime probes do not establish how quickly a human solves the puzzles. [Raw output](../evidence/v0.txt) · [Probe](../tests/probe.py).

## V1 — A playable and resumable campaign

Implemented six authored groves, an interactive three-bell plate, integer-count score matching, multi-note collisions, cooldown and tail checks, exact hints, editable slots, keyboard controls, visual and optional audio replay, progress storage and a catalogue. The JS engine was checked independently against complete schedules; browser automation took the normal UI through planning, failure, corrections, reload, all six completions and saved completion. Desktop, touch and reduced-motion paths were exercised. The implementer opened and inspected both initial screenshots at their actual sizes. The mobile intro currently joins two sentences after a suppressed break; record this for V2. Sound was exercised through the browser API and no audibility measurement was made.

[Engine results](../evidence/v1-algorithm.txt) · [Browser results](../evidence/v1-browser.txt) · [Desktop](../evidence/v1-desktop.png) · [Mobile](../evidence/v1-mobile.png) · [Completion](../evidence/v1-complete.png).

**Remaining at V1.** Independent feedback and fixes are pending. The six authored scores provide a finite campaign; V3 addresses repeat play against the generated-board comparison.
