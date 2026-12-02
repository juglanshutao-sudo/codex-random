# Development record

## V0 · does document order recover the correct pitch?

Goal: isolate the ambiguity in a multi-voice rewind. Implemented a four-note comparison between the last declaration seen in XML and a lookup by measure position. Executed `python3 -B evidence/v0.py`. The third event is a second voice returning to the beginning of the bar. Direct scanning reported 63 while position-aware lookup gave the hand-predicted 58. The spike did not yet handle staff scopes, spellings or exported scores. [Recorded result](../evidence/v0.txt)

## V1 · an export a score editor can reopen

Implemented the normal CLI, MusicXML/MXL input, part and staff declarations, exact quarter offsets, note and change CSVs, enharmonic spelling, microtones, live printed part labels and explicit scope provenance. Added two unmodified licensed regression fixtures and an original two-staff counterexample.

Executed `python3 -B verify.py` using Python 3.12.14. The independent test file checks all 10 original note events against hand-derived expectations, saves and reopens a zipped score, detects bad input with empty stdout, and checks that both CSVs reproduce. The 11 instrumental parts in 72b agree at 72; one is spelled B-sharp 4, ten C5. 72c gives 63, 58 and 58 while retaining the changed part label. Ran the two publisher-edition checks, yielding 1,951 and 186 pitched rows, with seven hand-checked sample events. [Offline run](../evidence/verify-v1.txt) · [Edition checks](../evidence/published.txt)

Current limits include mid-measure divisions changes and octave doubling. These raise explicit errors. No performed-sound claim or playback is made. Independent V2 review and subsequent reference-driven V3 work are pending.

## V2 · a divisions change on a rewound voice
Reviewer beta supplied two encodings of one two-voice measure. At V1 the second encoding moved D4 from quarter 1 to 2 and applied a future transposition, yielding C4. The primary agent added both encodings as CLI regressions and observed the failure before changing the parser. The parser now resolves a single effective scale for the measure in raw duration units before assigning onsets. Conflicting boundary declarations and distinct scales inside a measure produce diagnostics. Both encodings now produce D4 at quarter 1 without a declaration and Eb4 at 3/2. The two publisher examples still produce 1,951 and 186 events. Run `python3 -B verify.py` and the edition command in the README. See [the independent counterexample](reviews/P08-beta.md).
