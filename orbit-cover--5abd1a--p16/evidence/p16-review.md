# OrbitCover · independent product review

Reviewer P11 contributed no implementation. The V1 core matched `evidence/v1.sha256`. Checks used a separate temporary copy and CPython 3.12.14.

## Blind inspection

Before reading the implementation or author notes, opened the actual puzzle sheet and answer key PNGs. The first sheet gives a 24-cell blank board, seven keyed tiles, counts and the transformation policy. The second uses letter labels as well as color, so matching a region to the inventory remains possible in monochrome. Neither sheet clips the board, tray, or heading at the supplied render dimensions. The puzzle's instructions and the answer header distinguish which page to print first.

## V1 functional review

Ran `python orbitcover.py compile <source> --out <fresh-dir>` from the frozen copy for five independently authored domino fixtures. Two inventory entries supplied different orientations of the same domino. A small independent recursion that pairs the first remaining cell with each orthogonal neighbor produced 36 covers on 4×4, 95 on 5×4, 2 on a 4×4 ring, 4 on two separate 2×2 islands, and 1 on a concave six-cell board. The CLI reported the same five counts. Independently inspected every witness for piece length, adjacency, exact board coverage, unique geometry and correct number of pieces. Recompiling each saved source reproduced the corresponding witness file byte for byte and its certificate matched the SHA-256 of the saved source. The four original compiler test methods also passed.

| Finding and evidence | User impact and requested correction |
| --- | --- |
| A three-cell board with a single domino produced `impossible / area_mismatch` normally. With `--timeout 0`, the certificate still recorded area 3 and 2 but changed to `inconclusive / timeout`. | Users get an inconclusive verdict despite a complete zero-search contradiction already computed. Use the area proof before the time-limited geometric search. |
| Raw JSON containing both `"board":["###"]` and `"board":["##"]` compiled cleanly with one domino and produced a unique certificate, despite one interpretation being impossible. The editable saved source silently lost the first field. | Reject duplicate member names in top-level and nested source objects before publishing any bundle. |

Both findings were sent to project owner P16 with reproducers. Review conclusions are specific to product functionality and actual supplied renderings.

## V2 independent retest

The four executable files matched `evidence/v2.sha256` in a fresh copy. The zero-timeout 3:2 area contradiction now yields `impossible / area_mismatch` and exhaustive true. Duplicated `board` and nested `count` each exited 2, identified the conflicting key and published no bundle. All five witness enumerations and regenerated streams still matched the oracle. Both V1 findings are closed.

## V3 independent retest

The five final runtime files matched `evidence/v3.sha256` in another fresh copy. `python -B -m unittest discover -s tests -v` passed all 10 tests. `python orbitcover.py audit examples/long-gallery` independently recounted 8 witnesses in 2 classes of size 4.

Independently enumerated and canonicalized dominoes on square boards using explicit coordinate rotation and mirror permutations, separate from the project's board-map code. The 2×2 case yielded two fixed-board covers and one class under either transformation policy. On 4×4, the 36 covers formed 12 rotation classes (two size 1, three size 2, seven size 4), or 9 classes when reflection was allowed (four size 2, three size 4, two size 8). The CLI audit matched every histogram. With reflection disabled, a left-handed L tile had one cover on the matching asymmetric board and none on its mirror. A capped two-witness input stayed partial with no recount or exact class total. After replacing 36 witnesses with a single valid witness and declaring it unique, audit exited 2 and reported its independent count of 36. Product review passes for the inspected final version and tested scope.

## 2026-12-01 UTC · final staged-file retest

I am the original reviewer, /root/p11. I wrote the blind observations, V1 findings and V2/V3 retests above. At the batch lead's request I exported the project's staged files using read-only Git operations into a new temporary directory. All five runtime digests matched `evidence/v3.sha256` and all 11 current tests passed. I compiled Tidal Gate, recompiled its saved source and compared all five bundle files byte for byte. Independent coordinate inspection found exactly seven pieces covering the 24 target cells once each. The two SVGs parsed as A4, the reopened audit recounted one solution, and the shipped Long Gallery audit recounted eight solutions in two symmetry classes. This retest changed only the review record.
