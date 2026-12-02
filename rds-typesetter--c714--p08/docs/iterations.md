# Development record

## V0 • Addressed text

**Goal, 2026-12-01.** Check whether storing payloads by segment number can recover a terminated message whose terminal group arrives first. Passing condition set before execution: all six permutations of JACK 96.9 decode identically with address-ordered assembly; chronological concatenation should reproduce the message in only one permutation. Missing address 1 must leave an unresolved gap. This is a local mechanism spike, not a population study.

**Change and check.** The spike reads the recorded JACK excerpt and permutes all three payloads. Run `python -B tests/spike.py`. [Raw output](../evidence/v0.txt) shows six addressed successes, one arrival-order success and the expected missing segment. Remaining work included station identity, flag/width changes, ambiguous repeats, source positions, actual CLI export and verification.

## V1 • Editorial workflow

**Goal.** Replay a physical-line prefix and publish exact source-backed text while blocking holes, incompatible observations and unknown control characters. Implemented a Python CLI and a byte-evidence assembler, capture-bound JSON editions and independent fixture expectations. The first test invocation stopped at the missing assembler module. With the implementation in place, `python -B -m unittest discover -s tests -v` passed all 12 tests.

**Exercise.** Ran list on the three recorded inputs and on the constructed interleaved shift, inspected a conflicting message, exported two selected messages to examples/edition.json and reopened them against the same capture. See [test/CLI transcript](../evidence/v1.txt), [inventory](../evidence/shift-list.txt), [cell proof](../evidence/conflict.txt) and [edition](../examples/edition.json). Consumer can rerun all commands from the README. Remaining limitation: if a station changes content without flipping its flag, conflicting bytes block export for the entire epoch. Separate an explicitly evidenced boundary before publishing either version. Independent review is coordinated at batch level.

## V3 • Mark a source-anchored editorial boundary

**Goal.** An editor with evidence of a message restart inside one unflipped flag epoch needs to release the later copy while keeping the earlier unfinished copy and original source. Added repeatable `--split PI@LINE=REASON` to inventory, character proof, ledger and export. An edition-2 stores the decision and exact source SHA-256, and its verifier reapplies the same boundary. Existing edition-1 output continues to verify.

**Change and check.** Before implementation, the new positive tests failed at the unrecognised split option. Ran the README's revised workflow, including an actual write and reopen, and repeated the 12 earlier tests plus three editorial test methods. The [transcript](../evidence/v3.txt) records the original conflict, two separated epochs, raw groups with the editorial reason, both proof verification results and all 15 passing methods. `A501.2` contains only OPEN and remains partial. `A501.3` authenticates the observed OVEN bytes and terminal CR relative to the declared split. Wrong station, unknown or empty line, a natural boundary, duplicate markers, control characters in a reason and a changed edition anchor are rejected. Reproduction uses Python's standard library. The text of a reason is an editorial judgment and carries no cryptographic signature.

## V2 · Independent review correction

The reviewer produced a conflicting repeated text key inside an edition. The verifier now rejects duplicate keys at any JSON object level before comparison. Existing single-valued editions retain their replay semantics.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `01a90097f82fe6f1405c98de6826d7439b270058`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
