# Iterations

## V0 · whole-phrase search

Enumerated every complete path through a three-chord exercise to test the design hypothesis recorded in design.md. Ran `python spike.py`. Both methods returned 18 on 12 paths through layers of 2, 3 and 2 voicings. [Raw output](../evidence/v0.txt). This validates the objective on that fixture. It does not evaluate stylistic preference.

## V1 · from a score to a listening exercise

Added text parsing, complete chord coverage, specified inversions, per-pair transition costs, optimal-continuation alternatives and the type-1 MIDI writer. Ran the README workflow and reopened the generated MIDI with a separate byte-level reader. Each voice had eight note pairs starting at 0, 480, 720, 1440, 1920, 2400, 2880 and 3360 ticks. Tempo 714286 µs/quarter. The demo workbook sums to 94. [Reader output](../evidence/midi-readback.txt) · [Tests](../evidence/v1-tests.txt). Alternatives are described but this version can only render the lowest-cost one. Independent review pending.
