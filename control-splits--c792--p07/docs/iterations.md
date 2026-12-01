# Iterations

## V0 — repeated controls and a missed punch

Goal: establish whether a repeated control can be aligned without giving a missed punch a fabricated time. The independent enumeration in `evidence/v0.py` uses a literal five-leg card and lists both possible visits for an unmarked repeat. It confirms that the leg after a missing endpoint is also unknown. The probe omits real XML parsing and ranking. Run `python evidence/v0.py`; its preserved output is `evidence/v0.txt`.

## V1 — one-course review

Goal: move from one literal card to a runnable coach’s report. The CLI reads namespaced XML, groups by race and assigned course, aligns verified visits, quarantines timing inversions, ranks eligible legs and exports endpoint provenance. The 12 test cases include a hand-scored field and all 480 combinations of length-4 binary courses with observations of lengths 1 through 4. The independently authored IOF butterfly sample verifies actual interchange. The bundled course passed the official XSD using lxml. See `evidence/v1-tests.txt`, `evidence/external-check.txt` and the SHA-256 manifests.

Residual limits: board-style score events and relays need other data models. A known-loss subtotal alone does not measure a missing interval. A future two-runner comparison could time a complete interval between shared anchors and preserve the ambiguity of the legs within that interval.

## V2 — classify the result transmission

The independent reviewer reproduced correct club and IOF vectors, then changed the XML envelope to Delta and obtained misleading standings. The IOF schema defines Delta as changed records and defaults an absent status to Complete. The revised loader rejects Delta and unknown values, and both review formats and the group listing identify Snapshot as provisional. Four CLI-level regression tests exercise both formats, inventory, the schema default and rejected inputs. All 16 tests passed. See `evidence/v2-tests.txt` and `evidence/v2-sha256.txt`. Merging a sequence of delta feeds requires external state and is outside this single-file review.

## V3 — two-runner intervals across a missed punch

The known-loss subtotal supplies only timing against the fastest leg. A coach following two named runners can also directly observe their elapsed difference between shared checkpoints. The new `--duel` workflow intersects the two verified endpoint sequences, computes the signed first-minus-second time between successive shared checkpoints, separates multi-leg intervals from individually observed splits, and reports the uncovered tail when a finish is absent. Both source endpoint lists travel with the JSON.

The test fixture gives an independent check. Inez took 145 s to station 45 and Asha 125 s, with the first visit to 31 missing for Inez. Their next three interval differences are −5, 0 and −5 s. Together the differences equal the 10 s finish gap. Only three of five legs admit individual attribution. Otis stopped after station 45, so his comparison ends there at +5 s against Asha and leaves three legs uncovered. Seven duel regressions verify signed order, incomplete tails, no evidence, ambiguous input roles and timing resolution. All 23 tests and the original IOF external checks pass. See `evidence/v3-tests.txt`, `evidence/pine-duel.txt` and `evidence/v3-sha256.txt`.

Residual interpretation: a competitor who skipped a station may have traveled a different distance. The pair report compares elapsed clocks at shared stations. A coach needs route or map evidence to explain the cause of any difference.
