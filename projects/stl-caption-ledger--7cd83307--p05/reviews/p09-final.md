# Subtitle Spool final recheck

Reviewer task `/root/p09`. Frozen revision `750aa890`, directory `/tmp/final-review/P05`. Debian Linux, Python 3.12.14, PYTHONDONTWRITEBYTECODE=1. Entry SHA-256 f097802e96a0d315caa21d9476eb5e15a43e09a4c57698d39ddb4bf115b05e06; decoder SHA-256 6ac8b317ced7356705bbe9a33448f7be0f46d253e17841e7b1111914bab71aaf.

**Decision: accept for the documented single-volume preflight workflow. Both P1 review findings are fixed.**

## Independently repeated upstream probes

Passed each exact byte string through `python3 spool.py --format json -` and decoded stdout as JSON. Upstream IRT 0056 file SHA-256 7fcf343a5d56bf39c062ab9acd49532eccaef1ee99fac3b9fdceb6fa51b5ce37, same source as V1 review. Four logical cues remain available in every case.

| Mutation on the upstream bytes | Status and observed diagnostics |
|---|---|
| Original | 2. Declared TNB 1 and TNS 4, only count_mismatch at 238 for four actual blocks. |
| Set [238:248] to b'4    4    ' | 0. Parsed counts 4 and 4. |
| Set [238:248] to b'    4    4' | 0. Parsed counts 4 and 4. |
| Set [238:248] to b'     4    ' or b'0 0044    ' | 2. Invalid_count at 238; TNS remains 4. |
| Normalize counts b'0000400004', set [1281:1283] to little-endian 2 | 2. Duplicate_cue at 1281 across the group boundary, sequence gap at 1409. |
| Same normalized counts, set [1281:1283] to little-endian 93 | 2. Number_sequence at 1281 and 1409. |

## Extended release checks

- `python3 -m unittest discover -s tests -v` passed all 13 tests. Both `python3 spool.py --format json examples/night-quay.stl` and the corresponding text command produced byte-identical checked-in evidence.
- `python3 experiments/compare_irt.py` returned 0. Parsed JSON equalled evidence/irt-v3.json, covering the nine narrow external fixture assertions. Sample coverage remains documented for the other character sets and full on-screen display.
- `python3 spool.py --at N examples/night-quay.stl`: 1151 and 1296 independently returned é at index 110 with both source offsets, from continuation and final respectively. 1152 identified private SGN, 1279 private TF, 1029 TCI, and 1535 final padding. 1536 and -1 exited 2 with the file-size diagnostic.
