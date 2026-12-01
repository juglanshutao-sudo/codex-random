# Development record

## V0 • Addressed text

**Goal, 2026-12-01.** Check whether storing payloads by segment number can recover a terminated message whose terminal group arrives first. Passing condition set before execution: all six permutations of JACK 96.9 decode identically with address-ordered assembly; chronological concatenation should reproduce the message in only one permutation. Missing address 1 must leave an unresolved gap. This is a local mechanism spike, not a population study.

**Change and check.** The spike reads the recorded JACK excerpt and permutes all three payloads. Run `python -B tests/spike.py`. [Raw output](../evidence/v0.txt) shows six addressed successes, one arrival-order success and the expected missing segment. Remaining work included station identity, flag/width changes, ambiguous repeats, source positions, actual CLI export and verification.

## V1 • Editorial workflow

**Goal.** Replay a physical-line prefix and publish exact source-backed text while blocking holes, incompatible observations and unknown control characters. Implemented a Python CLI and a byte-evidence assembler, capture-bound JSON editions and independent fixture expectations. The first test invocation stopped at the missing assembler module. With the implementation in place, `python -B -m unittest discover -s tests -v` passed all 12 tests.

**Exercise.** Ran list on the three recorded inputs and on the constructed interleaved shift, inspected a conflicting message, exported two selected messages to examples/edition.json and reopened them against the same capture. See [test/CLI transcript](../evidence/v1.txt), [inventory](../evidence/shift-list.txt), [cell proof](../evidence/conflict.txt) and [edition](../examples/edition.json). Consumer can rerun all commands from the README. Remaining limitation: if a station changes content without flipping its flag, conflicting bytes block export for the entire epoch. Separate an explicitly evidenced boundary before publishing either version. Independent review is coordinated at batch level.
