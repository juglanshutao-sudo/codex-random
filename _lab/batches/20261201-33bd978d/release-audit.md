# Independent release audit · batch 20261201-33bd978d

Auditor /root/release_audit. I inspected the batch selection, batch verifier, catalog generator, project metadata, actual evidence paths, author/reviewer assignments and supplied demos. Scope P01–P06, P08, P10–P12, P15–P16. P07, P09, P13 and P14 have separate reviewers. This audit made no repository or git changes.

## User-facing checks

From clean individual Git archives at b32a89b247734a813f23ae2ef8d7b571788fe4fc I opened or parsed the declared demos and ran the ordinary entry points below. The 12 projects contain 22 independent review records. Each has a distinct author and reviewer, and each research project has at least three distinct non-author reviewers. The 183 relative Markdown reference occurrences inspected across their final working trees resolved locally. All 34 artifact SHA-256 values checked in the clean archives matched. This tests review attribution, project isolation and archived outputs. It does not independently establish authors' claims about when they made a design decision.

| Slot | Observed |
| --- | --- |
| P01 | Regenerated the suite, phase sweep and figure. All panel files matched. Published PNG decoded at 1920×1110. |
| P02 | Regenerated trials, matched cases and figure. result.json matched byte for byte. Published PNG decoded at 1920×688. |
| P03 | lab.py check succeeded. I served the exact Git-archived atlas.html by local HTTP and opened it in Chromium. Two controls, 64 options and four SVG maps rendered. Selecting another map changed its geometry. No page exceptions or external dependencies were observed. Managed Chromium blocked direct file navigation for policy reasons. |
| P04 | Compressed a shipped 4,099-sample trace in adaptive mode, unpacked and compared the source and restored sample files byte for byte. The selector-cost PNG decoded at 1302×542. |
| P05 | Built the example EPUB from shipped code. Forward lookup of Roman page iv and reverse lookup from a percent-encoded chapter anchor both returned the expected located records. The Georgia comparison demo parsed. The external Georgia editions are optional and pinned by SHA-256 in their comparison program. |
| P06 | Compared the two shipped PO files against the POT. It returned blocking status 1, as documented, and stdout matched the published text demo exactly. |
| P08 | Parsed the bundled Consortium 3MF on a 60×41×20 mm bed. JSON reported two outside instances and the CLI returned the documented 1. The other sample's JSON report parsed. |
| P10 | Generated the Night Reef edition and reprinted its recipe. A recursive comparison found no difference between the two edition directories. The published PNG decoded at 1140×510. |
| P11 | Ran the bundled 12-operation event journal in two phases with a saved checkpoint. Concatenated outputs matched all checked-in JSONL panes byte for byte. |
| P12 | Executed demo.py on a fresh case and ran the held-out evaluation. The published history CSV contained three review entries. |
| P15 | Split the shipped reel, verified the segments, rejoined them and compared the complete BWF byte for byte. FFprobe decoded the demo as 96 kHz mono PCM, duration 2.136729 s. |
| P16 | Rendered the supplied target and three source recordings to a new directory. The output was byte-identical to the published mosaic. FFprobe decoded it as mono 24 kHz PCM, duration 12.900000 s. I made no subjective listening assessment. |

## Findings and disposition

- In the first archive the P03 MILP reviewer runner hard-coded a temporary checkout, the P05 reviewer fixture hard-coded a temporary output directory, and the three P11 reviewers expected to be placed beside an extracted project. Several scripts also required a specially configured Python path. The coordinator repaired the shipped copies. I independently ran all 11 corrected scripts from an unrelated working directory, using freshly copied project directories and removing PYTHONPATH. All 11 exited 0. The repair was pinned at 2d5ba24. The P03 MILP checked 40 independent optima and the P11 heap probe checked 803 outputs from 2,007 events across six restart points.
- The P01 project README initially stated the acceptance threshold was fixed before implementation while an independent reviewer found Git could not establish its timing. At 2d5ba24 the project README explicitly states that the protocol was first committed after the initial results and that independent review could verify the results against the threshold. The retained author protocol records the author's own chronology.
- At the initial checkpoint P11's catalog demo was the raw input journal and P15's was the uncut sample. Both work. The coordinator was advised to also point readers to P11's emitted records and P15's manifest or combined walkthrough. The report seen at the initial checkpoint was explicitly interim and cannot serve as evidence of default-branch delivery.
- Root owns final catalog rebuild, final batch report, and remote saved-commit verification. The tests above concern the 12 stated projects only.

## Four additional projects

I extracted individual project folders from clean Git commit 86210c38cfd352a46253f387a65559cded6eaed3 and ran the following checks. I used P07’s isolated dependency environment and P13’s Debian Python with GDAL/GEOS. For P09, P13 and P14, I served each project on a temporary local port. An independent Playwright journey interacted once at 1280 × 840 desktop resolution and again with actual touch inputs in a 390 × 844 emulated phone viewport. In all six runs the document fit the viewport, no page exception occurred, and the application made no external resource requests. I inspected six live screenshot captures in addition to checking UI state.

| Slot | Observed |
| --- | --- |
| P07 | The documented calendar migration displayed the March 9 meeting shifted by 30 minutes, the March 16 cancellation restored and the March 30 EXDATE restored. The complete generated JSON matched evidence/migration.json byte for byte. All 10 tests passed. |
| P09 | On both viewports I selected a nondefault gate, sent one unit, observed the day advance, reloaded to the same day, replayed the order, returned to the active game, opened and closed the rules and held water the next day. The static app had no package or runtime download. This pinned commit predates the last-day replay-selection fix and did not yet contain its README. The later working-tree README supplies the static-server command and links five screenshots, the rules and the stage evidence. |
| P13 | The documented CLI reproduced both the transparent Folio SVG and the proof SVG byte for byte. All 8 geometry/export tests passed. On both viewports I selected the third stroke, inserted a node, changed its Y coordinate to 42.5, downloaded the source JSON and verified the exact value. I downloaded SVG artwork with a path and reloaded the stored document. The system interpreter is required on this machine, as documented. |
| P14 | On each viewport I made a move, waited for the CPU’s reply, reloaded the saved game, imported the published 12-move match, observed the final 10–9 score, went back to move 11 and inspected pool B’s route. The static board rendered and accepted both desktop and touch actions. |

For P07, P13 and P14 all 34 relative Markdown link occurrences present at this pin resolved. P07 and P13 had non-author reports and matching hashes for all seven declared artifacts. The two games’ metadata still carried development status at this pinned revision, even though the runnable game checks succeeded. Publication status requires a later integration revision. The twelve-project observations above and these four additional checks now cover every project’s actual user-facing entry.

## Release closure · 2026-12-01 UTC

I repeated the publication checks from the immutable Git tree at **2cceda0fa408b4ea65d578224d984cb7ecf95a66**. All 16 records are certified. Their 90 run, demo, stage, reviewer-index and individual-review entries resolve to nonempty files. All 52 declared artifacts match their recorded SHA-256 digests. The 26 individual review records satisfy the per-project non-author requirements, and each code pin is an ancestor of the release commit. I checked 240 local Markdown link occurrences across the projects, including 122 in their primary READMEs. Every target exists.

P09 now ships its README with 11 working relative links. Its non-author report explicitly closes the historical and terminal replay issue at 539914a. All five published screenshots decoded. P14’s README has seven working relative links, and its non-author report covers the final 8c928f4 build. All four declared screenshots decoded. Each game's review index names its full code pin, and both games’ runtime and test files match those pins at the release commit. This closes the earlier local packaging qualifications. Public main-branch and shared-catalog verification are separate from this exact-tree audit.
